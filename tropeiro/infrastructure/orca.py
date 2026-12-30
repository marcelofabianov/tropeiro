"""Opens a command in the Orca editor, in a terminal of the project."""

import shlex
from pathlib import Path

from tropeiro.domain.place import Place
from tropeiro.infrastructure.place_command import ask
from tropeiro.infrastructure.terminals import PlaceError

_START_SECONDS = 60
# They would open the terminal, and the project, on another computer.
_REMOTE = ("ORCA_ENVIRONMENT", "ORCA_PAIRING_CODE")


def open_in_orca(folder: str, command: list[str]) -> None:
    _ask("open", timeout=_START_SECONDS)  # does nothing when it is already open
    project = f"path:{folder}"
    try:
        _ask("worktree", "show", "--worktree", project)
    except PlaceError:
        kind = "git" if (Path(folder) / ".git").exists() else "folder"
        _ask("repo", "add", "--path", folder, "--kind", kind)
    _ask("terminal", "create", "--worktree", project, "--command", shlex.join(command), "--focus")


def _ask(*arguments: str, **options: float) -> None:
    ask([Place.ORCA, *arguments, "--json"], without_env=_REMOTE, **options)
