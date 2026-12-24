"""Runs commands without blocking the window."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from gi.repository import Gio, GLib


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    output: str
    error: str


OnResult = Callable[[CommandResult], None]


def run(command: Sequence[str], on_result: OnResult) -> None:
    flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
    try:
        process = Gio.Subprocess.new(list(command), flags)
    except GLib.Error as error:
        on_result(CommandResult(False, "", error.message))
        return

    def finish(source: Gio.Subprocess, task: Gio.AsyncResult) -> None:
        try:
            _, output, error = source.communicate_utf8_finish(task)
        except GLib.Error as failure:
            on_result(CommandResult(False, "", failure.message))
            return
        on_result(CommandResult(source.get_successful(), output.strip(), error.strip()))

    process.communicate_utf8_async(None, None, finish)
