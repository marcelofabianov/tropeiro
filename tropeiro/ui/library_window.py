"""Table with the models of the Ollama library."""

from datetime import datetime

from gi.repository import Adw, Gio, Gtk

from tropeiro.domain.catalog import CatalogModel
from tropeiro.domain.fitness import BestFit, Hardware, find_best_fit
from tropeiro.domain.model import InstalledModel
from tropeiro.infrastructure.catalog_store import CatalogStore
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.infrastructure.model_downloads import ModelDownloads
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.downloads_group import DownloadsGroup
from tropeiro.ui.formatting import format_count
from tropeiro.ui.labels import describe_best_fit, describe_capabilities, explain_fitness
from tropeiro.ui.tables import TableRow, text_column, widget_column
from tropeiro.ui.variants_window import VariantsWindow
from tropeiro.ui.widgets import close_on_escape, show_toast, with_header

_MARGIN = 12
_WITHOUT_GRADE = -1
_FAVORITE_ICONS = {True: "starred-symbolic", False: "non-starred-symbolic"}


class LibraryWindow(Adw.Window):
    def __init__(
        self,
        parent: Gtk.Window,
        api: OllamaApi,
        site: LibrarySite,
        store: CatalogStore,
        downloads: ModelDownloads,
        hardware: Hardware | None,
    ) -> None:
        super().__init__(
            title="Instalar modelos", transient_for=parent, default_width=1140, default_height=700
        )
        self._api = api
        self._site = site
        self._store = store
        self._downloads = downloads
        self._hardware = hardware
        self.favorites = store.favorites
        self.installed: set[str] = set()
        self._create_filters()
        self._create_table()
        self._build()
        self._finished_signal = downloads.connect("finished", lambda *_: self._read_installed())
        self.connect("close-request", self._on_close)
        self._show_models(store.load_models())
        self._read_installed()
        if store.is_outdated(datetime.now().astimezone()):
            self.refresh()

    def _create_filters(self) -> None:
        self.search = Gtk.SearchEntry(placeholder_text="Nome, descrição ou recurso", hexpand=True)
        self.search.connect("search-changed", lambda _entry: self._filter_changed())
        self.favorites_button = Gtk.ToggleButton(label="Só favoritos", active=self._store.only_favorites)
        self.favorites_button.connect("toggled", self._on_only_favorites)
        self.refresh_button = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Atualizar a lista")
        self.refresh_button.connect("clicked", lambda _button: self.refresh())

    def _create_table(self) -> None:
        self.items = Gio.ListStore(item_type=TableRow)
        self._filter = Gtk.CustomFilter.new(lambda row: self._is_shown(row.value))
        self.table = Gtk.ColumnView(single_click_activate=True, show_row_separators=True, vexpand=True)
        filtered = Gtk.FilterListModel(model=self.items, filter=self._filter)
        self.rows = Gtk.SortListModel(model=filtered, sorter=self.table.get_sorter())
        self.table.set_model(Gtk.NoSelection(model=self.rows))
        self.table.connect("activate", lambda _table, position: self.open_variants(position))
        for column in (
            widget_column("Favorito", Gtk.Button, self._create_star, self._show_star),
            text_column(
                "Modelo", lambda model: model.name, lambda model: model.name, lambda model: model.description
            ),
            text_column("Nota", self._describe_grade, self._sort_grade),
            text_column("Instalado", lambda model: "Sim" if model.name in self.installed else ""),
            text_column("Downloads", lambda model: format_count(model.downloads), lambda m: m.downloads),
            text_column("Parâmetros", lambda model: ", ".join(model.parameter_sizes)),
            text_column("Recursos", self._describe_capabilities),
        ):
            self.table.append_column(column)

    def _build(self) -> None:
        filters = Gtk.Box(spacing=_MARGIN)
        filters.append(self.search)
        filters.append(self.favorites_button)
        self.status = Gtk.Label(xalign=0, wrap=True)
        self.status.add_css_class("dim-label")
        grades = Gtk.Label(label=explain_fitness(self._hardware), xalign=0, wrap=True)
        grades.add_css_class("dim-label")
        frame = Gtk.ScrolledWindow(child=self.table)
        frame.add_css_class("card")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=_MARGIN)
        for margin in ("top", "bottom", "start", "end"):
            content.set_property(f"margin-{margin}", _MARGIN)
        self.downloads_group = DownloadsGroup(self._downloads)
        for part in (filters, self.status, grades, frame, self.downloads_group):
            content.append(part)
        self.toasts = Adw.ToastOverlay(child=content)
        header = Adw.HeaderBar()
        header.pack_start(self.refresh_button)
        self.set_content(with_header(self.toasts, header))
        close_on_escape(self)

    def _on_close(self, _window: Gtk.Window) -> bool:
        self._downloads.disconnect(self._finished_signal)
        self.downloads_group.stop()
        return False

    def _grade(self, model: CatalogModel) -> BestFit | None:
        return find_best_fit(model.parameter_sizes, self._hardware) if self._hardware else None

    def _describe_grade(self, model: CatalogModel) -> str:
        return describe_best_fit(self._grade(model), len(model.parameter_sizes) > 1)

    def _sort_grade(self, model: CatalogModel) -> int:
        fit = self._grade(model)
        return fit.fitness if fit else _WITHOUT_GRADE

    @staticmethod
    def _describe_capabilities(model: CatalogModel) -> str:
        return describe_capabilities(model.capabilities)

    def _create_star(self, button: Gtk.Button) -> None:
        button.add_css_class("flat")
        button.connect("clicked", lambda _button: self.toggle_favorite(button.model_name, button))

    def _show_star(self, button: Gtk.Button, model: CatalogModel) -> None:
        button.model_name = model.name
        favorite = model.name in self.favorites
        button.set_icon_name(_FAVORITE_ICONS[favorite])
        button.set_tooltip_text("Tirar dos favoritos" if favorite else "Marcar como favorito")

    def toggle_favorite(self, name: str, button: Gtk.Button) -> None:
        self._store.set_favorite(name, name not in self.favorites)
        self.favorites = self._store.favorites
        self._show_star(button, CatalogModel(name))
        if self.favorites_button.get_active():
            self._filter_changed()

    def _on_only_favorites(self, button: Gtk.ToggleButton) -> None:
        self._store.only_favorites = button.get_active()
        self._filter_changed()

    def _is_shown(self, model: CatalogModel) -> bool:
        if self.favorites_button.get_active() and model.name not in self.favorites:
            return False
        return model.matches(self.search.get_text(), self._describe_capabilities(model))

    def _filter_changed(self) -> None:
        self._filter.changed(Gtk.FilterChange.DIFFERENT)
        self._show_status()

    def _show_status(self) -> None:
        shown, total = self.rows.get_n_items(), self.items.get_n_items()
        if not total:
            self.status.set_text("Carregando a lista de ollama.com…")
        elif not shown:
            self.status.set_text("Nenhum modelo encontrado com este filtro.")
        else:
            self.status.set_text(f"{shown} de {total} modelos. Clique em um para ver as versões e instalar.")

    def refresh(self) -> None:
        self.refresh_button.set_sensitive(False)
        self._site.list_models(self._on_models)

    def _on_models(self, models: list[CatalogModel] | None, error: str | None) -> None:
        self.refresh_button.set_sensitive(True)
        if models:
            self._store.save_models(models, datetime.now().astimezone())
            self._show_models(models)
        elif self.items.get_n_items():
            show_toast(self.toasts, f"Não foi possível atualizar a lista: {error}")
        else:
            self.status.set_text(f"Não foi possível ler a lista de ollama.com: {error}")

    def _show_models(self, models: list[CatalogModel]) -> None:
        self.items.splice(0, self.items.get_n_items(), [TableRow(model) for model in models])
        self._show_status()

    def _read_installed(self) -> None:
        self._api.list_installed(self._on_installed)

    def _on_installed(self, models: list[InstalledModel] | None, _error: str | None) -> None:
        installed = {model.name.split(":")[0] for model in models or []}
        changed, self.installed = installed != self.installed, installed
        if changed and self.items.get_n_items():  # an empty table may be showing an error
            self._show_models([row.value for row in self.items])

    def open_variants(self, position: int) -> None:
        model = self.rows.get_item(position).value
        VariantsWindow(self, model, self._api, self._site, self._downloads, self._hardware).present()
