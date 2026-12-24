"""Runs the installed Claude Code and Codex with an Ollama model. No account is used."""

import json
import shutil
import subprocess

import pytest

from tests.support.fake_ollama import THINKER
from tests.support.real_agents import isolated_env
from tropeiro.domain.agent import Agent, Origin, Permission
from tropeiro.domain.launch import LaunchChoice, build_plan

pytestmark = pytest.mark.e2e

QUESTION = "test-question"


@pytest.fixture
def ask(ollama, tmp_path):
    folder = tmp_path / "project"
    folder.mkdir()

    def run(agent, effort, permission):
        if not shutil.which(agent):
            pytest.skip(f"{agent} is not installed")
        # Codex downloads a model that is missing: THINKER is on the list of the fake API.
        choice = LaunchChoice(
            agent, Origin.OLLAMA, str(folder), THINKER, effort, permission, context_tokens=65536
        )
        plan = build_plan(choice, ollama.url)
        result = subprocess.run(
            without_interface(agent, plan.command),
            env=isolated_env(plan, ollama, tmp_path),
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=40,
            stdin=subprocess.DEVNULL,
            check=False,
        )
        assert "ok" in result.stdout, result.stderr[-500:]
        assert {body["model"] for body in ollama.conversations} == {THINKER}
        assert QUESTION in json.dumps(ollama.conversations)
        return ollama.conversations[-1], result.stderr

    return run


def without_interface(agent, command):
    if agent is Agent.CLAUDE:
        return [*command, "-p", QUESTION]
    # "codex exec" lacks the options that exist only in the interface.
    approval = command.index("--ask-for-approval")
    options = [item for item in command[1:approval] if item != "--no-daemon"]
    return ["codex", "exec", "--skip-git-repo-check", *options, *command[approval + 2 :], QUESTION]


def test_claude_uses_the_chosen_effort_and_context(ask):
    request, errors = ask(Agent.CLAUDE, "high", Permission.PLAN)
    assert request["output_config"]["effort"] == "high"
    assert "1m tokens" not in errors


def test_claude_without_reasoning(ask):
    request, _ = ask(Agent.CLAUDE, "none", Permission.ASK)
    assert request.get("thinking", {}).get("type") != "adaptive"


@pytest.mark.parametrize(
    ("effort", "permission", "sandbox"),
    [
        ("high", Permission.READ_ONLY, "read-only"),
        ("none", Permission.WORKSPACE_UNATTENDED, "workspace-write"),
    ],
)
def test_codex_uses_the_chosen_effort_and_sandbox(ask, effort, permission, sandbox):
    request, errors = ask(Agent.CODEX, effort, permission)
    assert request["reasoning"]["effort"] == effort
    assert f"sandbox: {sandbox}" in errors
