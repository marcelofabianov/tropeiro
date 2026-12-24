"""Models in memory, with the option to unload them."""

from collections.abc import Callable
from datetime import datetime

from gi.repository import Adw, Gtk

from tropeiro.domain.model import LoadedModel
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.formatting import describe_loaded


class LoadedModelsGroup(Adw.PreferencesGroup):
    def __init__(
        self, api: OllamaApi, notify_user: Callable[[str], None], on_unloaded: Callable[[], None]
    ) -> None:
        super().__init__(title="Modelos na memória", visible=False)
        self._api = api
        self._notify_user = notify_user
        self._on_unloaded = on_unloaded
        self.models: list[LoadedModel] | None = None  # None: not known yet
        self.rows: dict[str, tuple[Adw.ActionRow, Gtk.Button]] = {}
        self.unloading: set[str] = set()

    @property
    def names(self) -> list[str]:
        return [model.name for model in self.models or []]

    def show_models(self, models: list[LoadedModel] | None) -> None:
        self.models = models
        if models is None:
            self.set_description("Aguardando a resposta do Ollama…")
        else:
            self.set_description("" if models else "Nenhum modelo carregado.")
        for name in self.rows.keys() - set(self.names):
            self.remove(self.rows.pop(name)[0])
        now = datetime.now().astimezone()
        for model in models or []:
            self._show_model(model, now)

    def _show_model(self, model: LoadedModel, now: datetime) -> None:
        if model.name not in self.rows:
            self.rows[model.name] = self._add_row(model.name)
        row, button = self.rows[model.name]
        row.set_subtitle(describe_loaded(model, now))
        button.set_sensitive(model.name not in self.unloading)

    def _add_row(self, name: str) -> tuple[Adw.ActionRow, Gtk.Button]:
        button = Gtk.Button(
            label="Liberar",
            valign=Gtk.Align.CENTER,
            tooltip_text="Tira o modelo da memória sem parar o Ollama",
        )
        button.connect("clicked", lambda _button: self._unload(name))
        row = Adw.ActionRow(title=name, use_markup=False)
        row.add_suffix(button)
        self.add(row)
        return row, button

    def _unload(self, name: str) -> None:
        self.unloading.add(name)
        self.rows[name][1].set_sensitive(False)

        def finish(_answer: object, error: str | None) -> None:
            self.unloading.discard(name)
            # While it answers someone, Ollama only unloads the model at the end.
            requested = "Liberação pedida: o modelo sai quando não estiver em uso."
            self._notify_user(f"Não foi possível liberar {name}: {error}" if error else requested)
            self._on_unloaded()

        self._api.unload(name, finish)
