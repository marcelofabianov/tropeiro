"""Runs the main loop of GTK until something happens."""

import time
from collections.abc import Callable
from pathlib import Path

import gi

import tropeiro.ui  # noqa: F401  chooses the versions of GTK

gi.require_version("Gsk", "4.0")

from gi.repository import GLib, Gsk, Gtk  # noqa: E402  # isort: skip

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
    # There is nothing to draw while the window still has a new size to apply.
    drawings: list[Gsk.RenderNode] = []
    if not wait_until(lambda: (drawing := _draw(window)) and not drawings.append(drawing)):
        raise TimeoutError(f"nothing to draw for {file.name}")
    window.get_native().get_renderer().render_texture(drawings[0], None).save_to_png(str(file))


def _draw(window: Gtk.Window) -> Gsk.RenderNode | None:
    snapshot = Gtk.Snapshot()
    Gtk.WidgetPaintable.new(window).snapshot(snapshot, window.get_width(), window.get_height())
    return snapshot.to_node()
