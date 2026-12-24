"""Runs the main loop of GTK until something happens."""

import time
from collections.abc import Callable
from pathlib import Path

import tropeiro.ui  # noqa: F401  chooses the versions of GTK

from gi.repository import GLib, Gtk  # isort: skip

_TIMEOUT_SECONDS = 8
_PAUSE_SECONDS = 0.02
_ANIMATION_SECONDS = 0.8


def wait_until(condition: Callable[[], object], timeout: float = _TIMEOUT_SECONDS) -> bool:
    end = time.monotonic() + timeout
    loop = GLib.MainContext.default()
    while time.monotonic() < end:
        while loop.pending():
            loop.iteration(False)
        if condition():
            return True
        time.sleep(_PAUSE_SECONDS)
    return False


def let_pass(seconds: float) -> None:
    """Only to prove that something does not happen, or to end an animation."""
    wait_until(lambda: False, seconds)


def find_window(kind: type[Gtk.Window]) -> Gtk.Window | None:
    return next((window for window in Gtk.Window.list_toplevels() if isinstance(window, kind)), None)


def save_screenshot(window: Gtk.Window, file: Path) -> None:
    let_pass(_ANIMATION_SECONDS)
    snapshot = Gtk.Snapshot()
    Gtk.WidgetPaintable.new(window).snapshot(snapshot, window.get_width(), window.get_height())
    texture = window.get_native().get_renderer().render_texture(snapshot.to_node(), None)
    texture.save_to_png(str(file))
