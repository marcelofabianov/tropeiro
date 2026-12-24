"""Opens the installed opencode, one per permission. More than four at once start too slowly."""

import shutil
import subprocess
from dataclasses import dataclass

import pytest

from tests.support.fake_ollama import FakeOllama
from tests.support.real_agents import Screen, copy_opencode_settings, follow, isolated_env
from tropeiro.domain.agent import Agent, Origin, Permission
from tropeiro.domain.launch import LaunchChoice, build_plan
from tropeiro.infrastructure.agent_launcher import extend_path

extend_path()
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not shutil.which("opencode"), reason="opencode is not installed"),
]

ASKED = b"Permission required"
ACTING_TOOLS = {"edit", "write", "shell", "execute"}
CASES = {  # permission: (chosen model, effort, model sent)
    Permission.DEFAULT: ("mimo-code:latest", "none", "mimo-code"),
    Permission.ASK: ("huihui_ai/gemma-4-abliterated:12b", "high", "huihui_ai/gemma-4-abliterated:12b"),
    Permission.READ_ONLY: ("gemma4:latest", None, "gemma4"),
    Permission.APPROVE_ALL: ("small:1b", None, "small:1b"),
}


@dataclass
class Run:
    ollama: FakeOllama
    folders: dict
    screens: dict

    def acted(self, permission):
        folder = self.folders[permission]
        return [(folder / name).exists() for name in ("command.txt", "written.txt")]

    def tools(self, permission):
        model = CASES[permission][2]
        requests = [body for body in self.ollama.conversations if body["model"] == model]
        return {tool["function"]["name"] for body in requests for tool in body.get("tools", [])}

    def models_called(self):
        return {body["model"] for body in self.ollama.conversations}

    def asked(self):
        return ASKED in self.screens[CASES[Permission.ASK][2]].output

    def finished(self):
        acted = self.acted(Permission.DEFAULT) + self.acted(Permission.APPROVE_ALL)
        return self.asked() and bool(self.tools(Permission.READ_ONLY)) and all(acted)


def prepare(ollama, home, model, effort=None, permission=Permission.DEFAULT):
    folder = home / "project"
    folder.mkdir(parents=True)
    choice = LaunchChoice(Agent.OPENCODE, Origin.OLLAMA, str(folder), model, effort, permission)
    plan = build_plan(choice, ollama.url)
    copy_opencode_settings(home)
    return plan.command, isolated_env(plan, ollama, home), folder


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    result = Run(FakeOllama(), {}, {})
    for permission, (model, effort, sent) in CASES.items():
        home = tmp_path_factory.mktemp(permission)
        command, env, folder = prepare(result.ollama, home, model, effort, permission)
        result.folders[permission] = result.ollama.tool_folders[sent] = folder
        result.screens[sent] = Screen([*command, "--prompt", "diga oi"], env, folder)
    follow(result.screens, result.finished, result.models_called, timeout=40)
    for screen in result.screens.values():
        screen.close()
    yield result
    result.ollama.close()


def test_calls_only_the_chosen_models_with_their_efforts(run):
    assert run.models_called() == {sent for _, _, sent in CASES.values()}
    for _, effort, sent in CASES.values():
        requests = [body for body in run.ollama.conversations if body["model"] == sent]
        assert {body.get("reasoning_effort") for body in requests} == {effort}


@pytest.mark.parametrize("permission", [Permission.DEFAULT, Permission.APPROVE_ALL])
def test_acts_without_asking(run, permission):
    assert run.acted(permission) == [True, True]


def test_ask_stops_before_acting(run):
    assert run.asked()
    assert run.acted(Permission.ASK) == [False, False]


def test_read_only_has_no_way_to_act(run):
    tools = run.tools(Permission.READ_ONLY)
    assert "read" in tools
    assert not tools & ACTING_TOOLS
    assert run.acted(Permission.READ_ONLY) == [False, False]


def test_offers_only_ollama_models(ollama, tmp_path):
    _, env, folder = prepare(ollama, tmp_path, "gemma4")
    command = ["opencode", "models", "--standalone"]
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=30, env=env, cwd=folder, check=False
    )
    offered = result.stdout.split()
    assert offered
    assert all(model.startswith("ollama/") for model in offered)
