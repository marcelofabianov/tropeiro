"""Downloads in progress. Each window that shows them has its own group."""

from gi.repository import Adw, Gtk

from tropeiro.domain.catalog import DownloadProgress
from tropeiro.infrastructure.model_downloads import ModelDownloads
from tropeiro.ui.formatting import describe_download
from tropeiro.ui.gpu_group import UsageRow


class DownloadRow(UsageRow):
    def __init__(self, model: str, downloads: ModelDownloads) -> None:
        super().__init__(model)
        self.set_use_markup(False)
        self.cancel_button = Gtk.Button(
            icon_name="process-stop-symbolic", valign=Gtk.Align.CENTER, tooltip_text="Cancelar o download"
        )
        self.cancel_button.add_css_class("flat")
        self.cancel_button.connect("clicked", lambda _button: downloads.cancel(model))
        self.add_suffix(self.cancel_button)

    def show_progress(self, progress: DownloadProgress, canceling: bool) -> None:
        self.show_usage("Cancelando…" if canceling else describe_download(progress), progress.fraction)
        self.cancel_button.set_sensitive(not canceling)


class DownloadsGroup(Adw.PreferencesGroup):
    def __init__(self, downloads: ModelDownloads) -> None:
        super().__init__(title="Instalando", visible=False)
        self._downloads = downloads
        self.rows: dict[str, DownloadRow] = {}
        self._signal = downloads.connect("changed", lambda _downloads: self._show())
        self._show()

    def stop(self) -> None:
        """Must be called when the window closes: the downloads outlive it."""
        self._downloads.disconnect(self._signal)

    def _show(self) -> None:
        active = self._downloads.active
        for model in self.rows.keys() - active.keys():
            self.remove(self.rows.pop(model))
        for model, progress in active.items():
            if model not in self.rows:
                self.rows[model] = DownloadRow(model, self._downloads)
                self.add(self.rows[model])
            self.rows[model].show_progress(progress, self._downloads.is_canceling(model))
        self.set_visible(bool(active))
