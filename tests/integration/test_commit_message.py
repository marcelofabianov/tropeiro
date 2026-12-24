"""The hook that checks commit messages, in a temporary repository."""

import os
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

CHECK = Path(__file__).parents[2] / "scripts" / "commit-msg-check.sh"
IDENTITY = {
    f"GIT_{who}_{what}": "test@example.com" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")
}


@pytest.fixture
def git(tmp_path):
    # Inside a hook, Git points these variables to the real repository.
    clean = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    env = clean | IDENTITY | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}

    def run(*args):
        result = subprocess.run(
            ["git", *args], cwd=tmp_path, env=env, capture_output=True, text=True, check=False
        )
        return result.returncode == 0

    assert run("init", "--initial-branch=develop")
    hook = tmp_path / ".git" / "hooks" / "commit-msg"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f'#!/bin/sh\nexec "{CHECK}" "$1"\n')
    hook.chmod(0o755)
    assert run("commit", "--allow-empty", "-m", "feat: starts")
    return run


@pytest.fixture
def diverged(git):
    assert git("switch", "-c", "feature/other")
    assert git("commit", "--allow-empty", "-m", "feat: other")
    assert git("switch", "develop")
    return git


def test_accepts_the_message_git_writes_for_a_merge(diverged):
    assert diverged("merge", "--no-ff", "--no-edit", "feature/other")


def test_a_merge_does_not_give_authorship_to_an_ai(diverged):
    message = "Merge branch 'feature/other'\n\nCo-Authored-By: Someone <a@example.com>"
    assert not diverged("merge", "--no-ff", "-m", message, "feature/other")


@pytest.mark.parametrize("message", ["Merge branch 'other'", "adds something", "feat:nothing"])
def test_refuses_other_messages_outside_a_merge(git, message):
    assert not git("commit", "--allow-empty", "-m", message)
