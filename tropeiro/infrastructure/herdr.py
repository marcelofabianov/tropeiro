"""Opens a command in Herdr, in a new tab of the workspace of the folder."""

import shlex
import time
from pathlib import Path

from tropeiro.domain.place import Place
from tropeiro.infrastructure.place_command import ask
from tropeiro.infrastructure.terminals import PlaceError, open_terminal

_PROCESSES = Path("/proc")
_START_SECONDS = 20
_PAUSE_SECONDS = 0.2


def open_in_herdr(folder: str, command: list[str]) -> None:
    if not has_window():
        open_terminal(folder, [Place.HERDR])
    workspace = _find_workspace(_wait_for_panes(), folder)
    place = ["--cwd", folder, "--focus"]
    if workspace:
        created = ask([Place.HERDR, "tab", "create", "--workspace", workspace, *place])
    else:
        label = Path(folder).name or folder
        created = ask([Place.HERDR, "workspace", "create", "--label", label, *place])
    try:
        pane = created["result"]["root_pane"]["pane_id"]
    except (KeyError, TypeError) as error:
        raise PlaceError("Herdr did not tell the pane") from error
    ask([Place.HERDR, "pane", "run", pane, shlex.join(command)])


def has_window(processes: Path = _PROCESSES) -> bool:
    """Its server goes on without a window, and the agent would open where nobody sees it."""
    return any(_is_window(folder) for folder in processes.glob("[0-9]*"))


def _is_window(process: Path) -> bool:
    try:
        program, *arguments = (process / "cmdline").read_bytes().rstrip(b"\0").split(b"\0")
    except OSError:
        return False  # it has just ended
    return Path(program.decode(errors="replace")).name == Place.HERDR and not arguments


def _wait_for_panes() -> list[dict]:
    end = time.monotonic() + _START_SECONDS
    while True:
        try:
            return ask([Place.HERDR, "api", "snapshot"])["result"]["snapshot"]["panes"]
        except (PlaceError, KeyError, TypeError) as error:
            if time.monotonic() > end:
                raise PlaceError("Herdr did not answer") from error
        time.sleep(_PAUSE_SECONDS)


def _find_workspace(panes: list[dict], folder: str) -> str | None:
    return next((pane.get("workspace_id") for pane in panes if pane.get("cwd") == folder), None)
