"""Opens the agents installed on this computer in the chosen place."""

import os
import re
import shutil
import signal
import subprocess
import sys
from enum import StrEnum
from pathlib import Path

from tropeiro.domain.agent import Agent
from tropeiro.domain.launch import LaunchChoice, LaunchPlan
from tropeiro.domain.place import Place
from tropeiro.infrastructure.choice_store import encode_choice
from tropeiro.infrastructure.herdr import open_in_herdr
from tropeiro.infrastructure.orca import open_in_orca
from tropeiro.infrastructure.terminals import NoTerminalError, PlaceError, open_terminal

ENTRY_POINT = Path(__file__).resolve().parents[2] / "scripts" / "tropeiro"
ENTER_AGENT_FLAG = "--enter-agent"


class LaunchFailure(StrEnum):
    AGENT_MISSING = "agent-missing"
    DIRECTORY_MISSING = "directory-missing"
    EXTRA_DIRECTORY_MISSING = "extra-directory-missing"
    GIT_MISSING = "git-missing"
    TERMINAL_MISSING = "terminal-missing"
    PLACE_MISSING = "place-missing"
    PLACE_FAILED = "place-failed"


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


def installed_places() -> list[Place]:
    return [place for place in Place if is_installed(place)]


def is_installed(place: Place) -> bool:
    return place is Place.AUTOMATIC or shutil.which(place) is not None


def open_agent(choice: LaunchChoice) -> LaunchFailure | None:
    """The place runs our entry point, which becomes the agent. It may take seconds to start.

    The choice goes along: read from the database, it could already be the one of another launch,
    and a local project would open in the cloud.
    """
    failure = _find_what_is_missing(choice)
    if failure:
        return failure
    command = [sys.executable, str(ENTRY_POINT), ENTER_AGENT_FLAG, encode_choice(choice)]
    try:
        _open_place(choice.place, choice.directory, command)
    except NoTerminalError:
        return LaunchFailure.TERMINAL_MISSING
    except PlaceError:
        return LaunchFailure.PLACE_FAILED
    return None


def _find_what_is_missing(choice: LaunchChoice) -> LaunchFailure | None:
    if choice.agent not in installed_agents():
        return LaunchFailure.AGENT_MISSING
    if not Path(choice.directory).is_dir():
        return LaunchFailure.DIRECTORY_MISSING
    if not all(Path(directory).is_dir() for directory in choice.extra_directories):
        return LaunchFailure.EXTRA_DIRECTORY_MISSING
    if choice.worktree and not is_in_git(choice.directory):
        return LaunchFailure.GIT_MISSING
    return None if is_installed(choice.place) else LaunchFailure.PLACE_MISSING


def _open_place(place: Place, folder: str, command: list[str]) -> None:
    if place is Place.HERDR:
        open_in_herdr(folder, command)
    elif place is Place.ORCA:
        open_in_orca(folder, command)
    else:
        open_terminal(folder, command, None if place is Place.AUTOMATIC else place)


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
