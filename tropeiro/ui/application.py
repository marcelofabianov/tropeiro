"""The GTK application."""

from gi.repository import Adw, Gio, GLib

from tropeiro.ui.main_window import Backend, MainWindow
from tropeiro.ui.widgets import show_toast

APPLICATION_ID = "io.github.marcelofabianov.Tropeiro"
NOTICE_ACTION = "notice"


class Application(Adw.Application):
    def __init__(self, application_id: str | None = APPLICATION_ID) -> None:
        super().__init__(application_id=application_id)
        self._notice = ""  # waits for the window
        action = Gio.SimpleAction.new(NOTICE_ACTION, GLib.VariantType.new("s"))
        action.connect("activate", self._on_notice)
        self.add_action(action)

    def open_window(self, notice: str = "") -> int:
        if notice:
            self.register(None)
            # As an action, it also reaches a window that was already open.
            self.activate_action(NOTICE_ACTION, GLib.Variant("s", notice))
        return self.run([])

    def do_activate(self) -> None:
        (self.get_active_window() or MainWindow(self, Backend())).present()
        self._show_notice()

    def _on_notice(self, _action: Gio.SimpleAction, text: GLib.Variant) -> None:
        self._notice = text.get_string()
        self._show_notice()

    def _show_notice(self) -> None:
        window = next((window for window in self.get_windows() if isinstance(window, MainWindow)), None)
        if window and self._notice:
            show_toast(window.toasts, self._notice)
            self._notice = ""
