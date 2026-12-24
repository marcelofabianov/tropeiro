"""The GTK application."""

from gi.repository import Adw

from tropeiro.ui.main_window import Backend, MainWindow

APPLICATION_ID = "io.github.marcelofabianov.Tropeiro"


class Application(Adw.Application):
    def __init__(self, backend: Backend | None = None, application_id: str | None = APPLICATION_ID) -> None:
        super().__init__(application_id=application_id)
        self.backend = backend or Backend()

    def do_activate(self) -> None:
        (self.get_active_window() or MainWindow(self, self.backend)).present()
