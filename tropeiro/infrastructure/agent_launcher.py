"""Opens the agents installed on this computer in a terminal."""

import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
from collections.abc import Callable
from enum import StrEnum
from pathlib import Path

from gi.repository import Gio, GLib

from tropeiro.domain.agent import Agent
from tropeiro.domain.launch import LaunchChoice, LaunchPlan
from tropeiro.infrastructure.choice_store import encode_choice

ENTRY_POINT = Path(__file__).resolve().parents[2] / "scripts" / "tropeiro"
ENTER_AGENT_FLAG = "--enter-agent"

# In order of preference, and how each one takes the directory and the command.
TERMINALS: dict[str, Callable[[str, list[str]], list[str]]] = {
    "tilix": lambda folder, command: [f"--working-directory={folder}", f"--command={shlex.join(command)}"],
    "ghostty": lambda folder, command: [f"--working-directory={folder}", "-e", *command],
    "ptyxis": lambda folder, command: ["--new-window", f"--working-directory={folder}", "--", *command],
}


class LaunchFailure(StrEnum):
    AGENT_MISSING = "agent-missing"
    DIRECTORY_MISSING = "directory-missing"
    EXTRA_DIRECTORY_MISSING = "extra-directory-missing"
    GIT_MISSING = "git-missing"
    TERMINAL_MISSING = "terminal-missing"
    TERMINAL_FAILED = "terminal-failed"


def extend_path() -> None:
    """Opened from the GNOME menu, PATH lacks the folders where these programs install themselves."""
    home = Path.home()
    node_versions = sorted(home.glob(".nvm/versions/node/v*/bin"), key=_node_version, reverse=True)
    folders = [home / ".local/bin", home / ".opencode/bin", *node_versions, home / ".bun/bin"]
    current = os.environ.get("PATH", os.defpath).split(os.pathsep)
    missing = [str(folder) for folder in folders if folder.is_dir() and str(folder) not in current]
    os.environ["PATH"] = os.pathsep.join(current + missing)


def installed_agents() -> list[Agent]:
    return [agent for agent in Agent if shutil.which(agent)]


def open_in_terminal(choice: LaunchChoice) -> LaunchFailure | None:
    """The terminal runs our entry point, which becomes the agent.

    The choice goes along: read from the database, it could already be the one of another launch,
    and a local project would open in the cloud.
    """
    if choice.agent not in installed_agents():
        return LaunchFailure.AGENT_MISSING
    if not Path(choice.directory).is_dir():
        return LaunchFailure.DIRECTORY_MISSING
    if not all(Path(directory).is_dir() for directory in choice.extra_directories):
        return LaunchFailure.EXTRA_DIRECTORY_MISSING
    if choice.worktree and not is_in_git(choice.directory):
        return LaunchFailure.GIT_MISSING
    terminal = next((name for name in TERMINALS if shutil.which(name)), None)
    if not terminal:
        return LaunchFailure.TERMINAL_MISSING
    command = [sys.executable, str(ENTRY_POINT), ENTER_AGENT_FLAG, encode_choice(choice)]
    try:
        arguments = TERMINALS[terminal](choice.directory, command)
        Gio.Subprocess.new([terminal, *arguments], Gio.SubprocessFlags.NONE)
    except GLib.Error:
        return LaunchFailure.TERMINAL_FAILED
    return None


def become_agent(plan: LaunchPlan, directory: str) -> None:
    """Replaces this process with the agent."""
    _prepare(plan, directory)
    os.execvp(plan.command[0], plan.command)


def run_agent(plan: LaunchPlan, directory: str) -> int:
    """Waits for the agent, so that the caller can explain a failure before the terminal closes."""
    _prepare(plan, directory)
    # Ctrl+C belongs to the agent. A handler, unlike SIG_IGN, is not inherited by it.
    previous = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        return subprocess.run(plan.command, check=False).returncode
    finally:
        signal.signal(signal.SIGINT, previous)


def is_in_git(directory: str) -> bool:
    folder = Path(directory)
    return any((parent / ".git").exists() for parent in (folder, *folder.parents))


def _prepare(plan: LaunchPlan, directory: str) -> None:
    for name in plan.unset_env:
        os.environ.pop(name, None)
    os.environ.update(plan.set_env)
    os.chdir(directory)


def _node_version(folder: Path) -> list[int]:
    return [int(number) for number in re.findall(r"\d+", folder.parent.name)]
