"""Opens a command in one of the known terminals."""

import shlex
import shutil
from collections.abc import Callable

from gi.repository import Gio, GLib

from tropeiro.domain.place import Place

# In order of preference, and how each one takes the directory and the command.
TERMINALS: dict[str, Callable[[str, list[str]], list[str]]] = {
    Place.TILIX: lambda folder, command: [
        f"--working-directory={folder}",
        f"--command={shlex.join(command)}",
    ],
    Place.GHOSTTY: lambda folder, command: [f"--working-directory={folder}", "-e", *command],
    Place.PTYXIS: lambda folder, command: [
        "--new-window",
        f"--working-directory={folder}",
        "--",
        *command,
    ],
}


class PlaceError(Exception):
    """The place exists, but the agent did not open in it."""


class NoTerminalError(PlaceError):
    pass


def open_terminal(folder: str, command: list[str], name: str | None = None) -> None:
    """Without a name, the first one found."""
    name = name or next((name for name in TERMINALS if shutil.which(name)), None)
    if not name:
        raise NoTerminalError
    try:
        Gio.Subprocess.new([name, *TERMINALS[name](folder, command)], Gio.SubprocessFlags.NONE)
    except GLib.Error as error:
        raise PlaceError(error.message) from error
