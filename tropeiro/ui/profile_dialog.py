"""Asks for the name of a profile."""

from collections.abc import Callable, Sequence

from gi.repository import Adw, Gtk

from tropeiro.domain.profile import clean_name, is_same_name

_CANCEL = "cancel"
_SAVE = "save"
_EXPLANATION = "Guarda todas as escolhas desta janela, para abrir o agente com um clique."


class ProfileDialog(Adw.AlertDialog):
    def __init__(self, suggestion: str, existing: Sequence[str], on_save: Callable[[str], None]) -> None:
        super().__init__(heading="Salvar como perfil", default_response=_SAVE, close_response=_CANCEL)
        self._existing = existing
        self.add_response(_CANCEL, "Cancelar")
        self.add_response(_SAVE, "Salvar")
        self.set_response_appearance(_SAVE, Adw.ResponseAppearance.SUGGESTED)
        self.name = Adw.EntryRow(title="Nome", activates_default=True)
        self.name.connect("changed", self._on_name_changed)
        group = Adw.PreferencesGroup()
        group.add(self.name)
        self.set_extra_child(group)
        self.name.set_text(clean_name(suggestion))
        self._on_name_changed(self.name)
        self.connect(
            "response",
            lambda _dialog, response: response == _SAVE and on_save(clean_name(self.name.get_text())),
        )

    def _on_name_changed(self, entry: Gtk.Editable) -> None:
        name = clean_name(entry.get_text())
        replaced = next((item for item in self._existing if is_same_name(item, name)), None)
        self.set_response_enabled(_SAVE, bool(name))
        self.set_response_label(_SAVE, "Substituir" if replaced else "Salvar")
        self.set_body(f"O perfil {replaced} já existe e será substituído." if replaced else _EXPLANATION)
