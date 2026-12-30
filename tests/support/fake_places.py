"""Fake terminals, Herdr and Orca. Each one writes down how it was called."""

import json
from pathlib import Path

from tests.support.gtk import wait_until

_TERMINALS = ("tilix", "ghostty", "ptyxis")
_RECORD = """#!/bin/sh
rm -f '{folder}/herdr-is-stopped'
printf '%s\\n' "$@" > '{record}.tmp'; mv '{record}.tmp' '{record}'
"""
_LOG = """#!/usr/bin/python3 -I
import json, os, sys
folder, name = {folder!r}, {name!r}
arguments = sys.argv[1:]
with open(f"{{folder}}/{{name}}.log", "a") as log:
    log.write(json.dumps(arguments) + "\\n")
variables = [item for item in os.environ if item.startswith("ORCA_")]
if variables:
    sys.exit(f"unexpected {{variables}}")
if os.path.exists(f"{{folder}}/{{name}}-is-stopped"):
    sys.exit(1)
answers = json.load(open(f"{{folder}}/{{name}}.json"))
answer = answers.get(" ".join(arguments[:2]), answers.get(arguments[0], {{}}))
if answer == "fails":  # as Orca does: a valid answer, and the exit status tells
    print(json.dumps({{"ok": False, "error": {{"code": "invented"}}}}))
    sys.exit(1)
print(answer if isinstance(answer, str) else json.dumps(answer))
"""


class FakePlaces:
    def __init__(self, folder: Path, programs: Path) -> None:
        self._folder = folder
        for name in _TERMINALS:
            (programs / name).write_text(_RECORD.format(folder=folder, record=self._record(name)))
        for name in ("herdr", "orca-ide"):
            (programs / name).write_text(_LOG.format(folder=str(folder), name=name))
        created = {"result": {"root_pane": {"pane_id": "w7:p1"}}}
        self.answer("herdr", {"workspace create": created, "tab create": created})
        self.show_in_herdr([])
        self.answer("orca-ide", {})

    def _record(self, name: str) -> Path:
        return self._folder / f"{name}.txt"

    def read_terminal(self, name: str = "tilix") -> list[str]:
        """What the terminal received. Waits for it."""
        record = self._record(name)
        assert wait_until(record.exists)
        lines = record.read_text().splitlines()
        record.unlink()
        return lines

    def opened_terminals(self) -> list[str]:
        return [name for name in _TERMINALS if self._record(name).exists()]

    def answer(self, name: str, answers: dict) -> None:
        file = self._folder / f"{name}.json"
        known = json.loads(file.read_text()) if file.exists() else {}
        file.write_text(json.dumps(known | answers))

    def show_in_herdr(self, panes: list[dict]) -> None:
        self.answer("herdr", {"api snapshot": {"result": {"snapshot": {"panes": panes}}}})

    def stop_herdr(self) -> None:
        """Until a terminal opens it."""
        (self._folder / "herdr-is-stopped").touch()

    def calls(self, name: str) -> list[list[str]]:
        log = self._folder / f"{name}.log"
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def option(call: list[str], name: str) -> str:
    return call[call.index(name) + 1]
