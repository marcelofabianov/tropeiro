"""Runs slow work in a thread and answers in the main loop."""

import threading
from collections.abc import Callable
from typing import Any

from gi.repository import GLib

OnAnswer = Callable[[Any, str | None], None]  # (answer, None) or (None, error)

_EXPECTED = (OSError, ValueError, KeyError, TypeError, AttributeError)


def answer_later(work: Callable[[], Any], on_answer: OnAnswer) -> None:
    def run() -> None:
        try:
            answer, error = work(), None
        except _EXPECTED as failure:
            answer, error = None, str(failure) or type(failure).__name__
        GLib.idle_add(on_answer, answer, error)

    threading.Thread(target=run, daemon=True).start()
