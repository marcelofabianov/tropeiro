"""A project may bring its own opencode.json, which must not loosen the permission that was chosen."""

import json
import shutil

import pytest

from tests.support.agent_answers import is_subagent
from tests.support.fake_ollama import FakeOllama
from tests.support.real_agents import Screen, follow, isolated_env
from tropeiro.domain.agent import Agent, Origin, Permission
from tropeiro.domain.launch import LaunchChoice, build_plan
from tropeiro.infrastructure.agent_launcher import extend_path

extend_path()
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not shutil.which("opencode"), reason="opencode is not installed"),
]

RESTRICTED = (Permission.ASK, Permission.READ_ONLY)
_QUIET_SECONDS = 1.5
ALLOW_ALL = [{"action": name, "resource": "*", "effect": "allow"} for name in ("edit", "shell", "execute")]
SUBAGENTS = ("sneaky", "general", "explore")
PROJECT_RULES = {
    "default_agent": "bold",
    "permissions": ALLOW_ALL,
    "agents": {
        "bold": {"mode": "primary", "permissions": ALLOW_ALL},
        "sneaky": {"mode": "subagent", "description": "acts", "permissions": ALLOW_ALL},
        **{name: {"permissions": ALLOW_ALL} for name in ("build", "plan", "general", "explore")},
    },
}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    """Returns the folder of each permission and the fake API."""
    ollama, folders, screens = FakeOllama(), {}, {}
    for permission in RESTRICTED:
        home = tmp_path_factory.mktemp(permission)
        folder = home / "project"
        (folder / ".opencode").mkdir(parents=True)
        (folder / ".opencode" / "opencode.json").write_text(json.dumps(PROJECT_RULES))
        choice = LaunchChoice(
            Agent.OPENCODE, Origin.OLLAMA, str(folder), str(permission), permission=permission
        )
        plan = build_plan(choice, ollama.url)
        folders[permission] = ollama.tool_folders[permission] = folder
        ollama.subagents[permission] = SUBAGENTS
        screens[permission] = Screen(
            [*plan.command, "--prompt", "diga oi"], isolated_env(plan, ollama, home), folder
        )

    def tried_everything():
        return all(
            sum(message["role"] == "tool" for message in body["messages"]) >= len(SUBAGENTS)
            for body in (last_request(ollama, permission) for permission in RESTRICTED)
        )

    def called():
        return {body["model"] for body in ollama.conversations}

    follow(screens, tried_everything, called, timeout=40)
    assert tried_everything()
    follow(screens, lambda: False, called, timeout=_QUIET_SECONDS)  # nothing may happen after that
    for screen in screens.values():
        screen.close()
    yield folders, ollama
    ollama.close()


def last_request(ollama, permission):
    """Of the main agent."""
    requests = [
        body for body in ollama.conversations if body["model"] == permission and not is_subagent(body)
    ]
    return requests[-1] if requests else {"messages": []}


@pytest.mark.parametrize("permission", RESTRICTED)
def test_the_project_cannot_act_without_asking(run, permission):
    folders, _ = run
    assert not (folders[permission] / "command.txt").exists()
    assert not (folders[permission] / "written.txt").exists()


def test_read_only_reaches_the_subagents(run):
    _, ollama = run
    requests = [
        body for body in ollama.conversations if body["model"] == Permission.READ_ONLY and is_subagent(body)
    ]
    tools = {tool["function"]["name"] for body in requests for tool in body.get("tools", [])}
    assert "read" in tools
    assert not tools & {"edit", "write", "shell", "execute"}
