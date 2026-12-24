"""Versions of a model, with their sizes and the button to install each one."""

from gi.repository import Adw, Gio, Gtk

from tropeiro.domain.catalog import CatalogModel, ModelVariant
from tropeiro.domain.fitness import Fitness, Hardware, rate_file
from tropeiro.domain.model import InstalledModel
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.infrastructure.model_downloads import ModelDownloads
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.formatting import format_size
from tropeiro.ui.labels import describe_fitness, explain_fitness, translate_inputs
from tropeiro.ui.tables import TableRow, text_column, widget_column
from tropeiro.ui.widgets import close_on_escape, with_header

_MARGIN = 12


class VariantsWindow(Adw.Window):
    def __init__(
        self,
        parent: Gtk.Window,
        model: CatalogModel,
        api: OllamaApi,
        site: LibrarySite,
        downloads: ModelDownloads,
        hardware: Hardware | None,
    ) -> None:
        super().__init__(
            title=model.name, transient_for=parent, modal=True, default_width=860, default_height=560
        )
        self._api = api
        self._downloads = downloads
        self._hardware = hardware
        self.installed: set[str] | None = None  # None: Ollama has not answered
        self.buttons: dict[str, Gtk.Button] = {}
        self._create_table()
        self._build(model)
        self._signals = [
            downloads.connect("changed", lambda _downloads: self._show_buttons()),
            downloads.connect("finished", lambda *_: self._read_installed()),
        ]
        self.connect("close-request", self._on_close)
        self._read_installed()
        site.list_variants(model.name, self._on_variants)

    def _create_table(self) -> None:
        self.items = Gio.ListStore(item_type=TableRow)
        table = Gtk.ColumnView(show_row_separators=True, vexpand=True)
        rows = Gtk.SortListModel(model=self.items, sorter=table.get_sorter())
        table.set_model(Gtk.NoSelection(model=rows))
        for column in (
            text_column("Versão", lambda v: v.name, lambda v: v.name, lambda v: v.name),
            text_column("Tamanho", lambda v: format_size(v.size_bytes), lambda v: v.size_bytes),
            *self._create_grade_column(),
            text_column("Contexto", lambda variant: variant.context),
            text_column("Entrada", lambda variant: translate_inputs(variant.inputs)),
            widget_column("Instalar", Gtk.Button, self._create_button, self._bind_button),
        ):
            table.append_column(column)
        self.table = table

    def _create_grade_column(self) -> list[Gtk.ColumnViewColumn]:
        hardware = self._hardware
        if not hardware:
            return []

        def rate(variant: ModelVariant) -> Fitness:
            return rate_file(variant.size_bytes, hardware)

        return [text_column("Nota", lambda variant: describe_fitness(rate(variant)), rate)]

    def _build(self, model: CatalogModel) -> None:
        self.status = Gtk.Label(label="Carregando as versões…", xalign=0, wrap=True)
        self.status.add_css_class("dim-label")
        frame = Gtk.ScrolledWindow(child=self.table)
        frame.add_css_class("card")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=_MARGIN)
        for margin in ("top", "bottom", "start", "end"):
            content.set_property(f"margin-{margin}", _MARGIN)
        content.append(Gtk.Label(label=model.description, xalign=0, wrap=True))
        content.append(self.status)
        grades = Gtk.Label(label=explain_fitness(self._hardware), xalign=0, wrap=True)
        grades.add_css_class("dim-label")
        content.append(grades)
        content.append(frame)
        self.set_content(with_header(content))
        close_on_escape(self)

    def _on_close(self, _window: Gtk.Window) -> bool:
        for signal in self._signals:
            self._downloads.disconnect(signal)
        return False

    def _on_variants(self, variants: list[ModelVariant] | None, error: str | None) -> None:
        if variants is None:
            self.status.set_text(f"Não foi possível ler as versões: {error}")
            return
        if not variants:
            self.status.set_text("Este modelo só roda na nuvem do Ollama e não pode ser instalado.")
            return
        self.items.splice(0, 0, [TableRow(variant) for variant in variants])
        self._show_status()

    def _read_installed(self) -> None:
        self._api.list_installed(self._on_installed)

    def _on_installed(self, models: list[InstalledModel] | None, _error: str | None) -> None:
        self.installed = None if models is None else {model.name for model in models}
        self._show_buttons()
        self._show_status()

    def _show_status(self) -> None:
        if not self.items.get_n_items():
            return
        if self.installed is None:
            self.status.set_text("O Ollama não respondeu. Inicie-o para instalar.")
        else:
            self.status.set_text(f"{self.items.get_n_items()} versões. O download continua se você fechar.")

    def _create_button(self, button: Gtk.Button) -> None:
        button.connect("clicked", lambda _button: self._downloads.start(button.variant_name))

    def _bind_button(self, button: Gtk.Button, variant: ModelVariant) -> None:
        # The table reuses the button of a row that scrolled away.
        self.buttons = {name: other for name, other in self.buttons.items() if other is not button}
        self.buttons[variant.name] = button
        button.variant_name = variant.name
        self._show_button(button)

    def _show_buttons(self) -> None:
        for button in self.buttons.values():
            self._show_button(button)

    def _show_button(self, button: Gtk.Button) -> None:
        installed = button.variant_name in (self.installed or ())
        downloading = button.variant_name in self._downloads.active
        label = "Instalando…" if downloading else "Instalado" if installed else "Instalar"
        button.set_label(label)
        button.set_sensitive(self.installed is not None and not installed and not downloading)
