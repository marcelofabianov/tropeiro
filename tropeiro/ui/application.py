"""The GTK application."""

from gi.repository import Adw

from tropeiro.ui.main_window import Backend, MainWindow

APPLICATION_ID = "io.github.marcelofabianov.Tropeiro"


class Application(Adw.Application):
    def __init__(self, application_id: str | None = APPLICATION_ID) -> None:
        super().__init__(application_id=application_id)

    def do_activate(self) -> None:
        (self.get_active_window() or MainWindow(self, Backend())).present()
