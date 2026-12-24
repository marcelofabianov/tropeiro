"""Models on disk, with the option to delete them."""

from collections.abc import Callable

from gi.repository import Adw, GLib, Gtk

from tropeiro.domain.model import InstalledModel
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.formatting import describe_installed, format_size
from tropeiro.ui.widgets import close_on_escape, confirm_destructive, show_toast, with_header


class ModelsWindow(Adw.Window):
    def __init__(self, parent: Gtk.Window, api: OllamaApi, loaded_names: Callable[[], set[str]]) -> None:
        super().__init__(
            title="Modelos instalados",
            transient_for=parent,
            modal=True,
            default_width=480,
            default_height=520,
        )
        self._api = api
        self._loaded_names = loaded_names
        self.rows: dict[str, tuple[Adw.ActionRow, Gtk.Button]] = {}
        self.deleting: set[str] = set()
        self.group = Adw.PreferencesGroup(description="Carregando…")
        page = Adw.PreferencesPage()
        page.add(self.group)
        self.toasts = Adw.ToastOverlay(child=page)
        self.set_content(with_header(self.toasts))
        close_on_escape(self)
        self.reload()

    def reload(self) -> None:
        self._api.list_installed(self._on_listed)

    def _on_listed(self, models: list[InstalledModel] | None, error: str | None) -> None:
        if models is None:
            # The description reads markup, and the error may contain "<" and "&".
            message = f"Não foi possível listar os modelos: {error}"
            self.group.set_description(GLib.markup_escape_text(message))
            return
        self.group.set_description("" if models else "Nenhum modelo instalado.")
        for row, _ in self.rows.values():
            self.group.remove(row)
        largest_first = sorted(models, key=lambda model: -model.size_bytes)
        self.rows = {model.name: self._add_row(model) for model in largest_first}

    def _add_row(self, model: InstalledModel) -> tuple[Adw.ActionRow, Gtk.Button]:
        button = Gtk.Button(
            icon_name="user-trash-symbolic",
            valign=Gtk.Align.CENTER,
            tooltip_text="Apagar do disco",
            sensitive=model.name not in self.deleting,
        )
        button.add_css_class("flat")
        button.connect("clicked", lambda _button: self._confirm_delete(model))
        row = Adw.ActionRow(title=model.name, subtitle=describe_installed(model), use_markup=False)
        row.add_suffix(button)
        self.group.add(row)
        return row, button

    def _confirm_delete(self, model: InstalledModel) -> None:
        if model.name in self._loaded_names():
            show_toast(self.toasts, "O modelo está na memória. Libere-o antes de apagar.")
            return
        body = (
            f"{model.name} ({format_size(model.size_bytes)}) será apagado do disco. Não dá para "
            "desfazer: para usar de novo, será preciso baixar ou criar o modelo outra vez.\n\n"
            "O espaço liberado pode ser menor se outro modelo usar os mesmos arquivos."
        )
        confirm_destructive(self, "Apagar o modelo?", body, "Apagar", lambda: self._delete(model.name))

    def _delete(self, name: str) -> None:
        self.deleting.add(name)
        if name in self.rows:
            self.rows[name][1].set_sensitive(False)

        def finish(_answer: object, error: str | None) -> None:
            self.deleting.discard(name)
            failure = f"Não foi possível apagar {name}: {error}"
            show_toast(self.toasts, failure if error else f"{name} foi apagado.")
            self.reload()

        self._api.delete(name, finish)
