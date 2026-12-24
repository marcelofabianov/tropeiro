"""Reads the log of the Ollama service."""

from collections.abc import Sequence

from tropeiro.infrastructure.process import CommandResult, OnResult, run
from tropeiro.infrastructure.systemd import OLLAMA_UNIT

SHOWN_LINES = 200
_READ_LINES = 5000  # read before our own polling is filtered out


class ServiceJournal:
    def __init__(self, unit: str = OLLAMA_UNIT, journalctl: Sequence[str] = ("journalctl",)) -> None:
        self.unit = unit
        self.journalctl = tuple(journalctl)

    def read(self, on_result: OnResult) -> None:
        options = ["--unit", self.unit, "--lines", str(_READ_LINES), "--no-pager", "--quiet"]

        def finish(result: CommandResult) -> None:
            on_result(CommandResult(result.ok, without_polling(result.output), result.error))

        run([*self.journalctl, *options], finish)


def without_polling(output: str) -> str:
    """Drops the /api/ps requests: our window sends one every few seconds and Ollama logs them all."""
    lines = [line for line in output.splitlines() if not ("[GIN]" in line and line.endswith('"/api/ps"'))]
    return "\n".join(lines[-SHOWN_LINES:])
