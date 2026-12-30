"""Changes a profile, with the same choices of the agent window."""

import sqlite3
from collections.abc import Callable
from pathlib import Path

from gi.repository import Adw, GLib, Gtk

from tropeiro.domain.model import InstalledModel, ModelDetails
from tropeiro.domain.profile import Profile, clean_name, is_same_name
from tropeiro.domain.reasoning import Efforts
from tropeiro.infrastructure.choice_store import ChoiceStore, SavedChoices
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.profile_store import ProfileStore
from tropeiro.ui import labels
from tropeiro.ui.agent_window import AgentWindow
from tropeiro.ui.widgets import show_toast


class ProfileWindow(AgentWindow):
    def __init__(
        self,
        parent: Gtk.Window,
        api: OllamaApi,
        store: ChoiceStore,
        profiles: ProfileStore,
        profile: Profile,
        on_saved: Callable[[], None],
    ) -> None:
        self._profile = profile  # the window fills itself while it is created
        self._others = [item.name for item in profiles.load() if item.id != profile.id]
        super().__init__(parent, api, store, profiles, on_saved)
        self.set_title("Editar perfil")
        self.view.add_top_bar(self.banner)

    def _load_saved(self) -> SavedChoices:
        choice = self._profile.choice
        return SavedChoices(choice.agent, {choice.agent: choice})

    def _start_directory(self) -> str:
        """Even if it no longer exists: replacing it in silence would open the agent elsewhere."""
        return self._profile.choice.directory

    def _create_rows(self) -> None:
        super()._create_rows()
        self.banner = Adw.Banner()
        self.name = Adw.EntryRow(title="Nome", text=self._profile.name)
        self.name.connect("changed", self._on_name_changed)
        self.name_group = Adw.PreferencesGroup()
        self.name_group.add(self.name)

    def _create_buttons(self) -> None:
        super()._create_buttons()
        self.open_button.set_visible(False)
        self.save_button.set_label("Salvar alterações")
        self.save_button.add_css_class("suggested-action")

    def _list_groups(self) -> list[Adw.PreferencesGroup]:
        return [self.name_group, *super()._list_groups()]

    def _on_name_changed(self, _entry: Gtk.Editable) -> None:
        used = self._find_other_with_the_name()
        text = f"O perfil {used} já existe. Escolha outro nome." if used else ""
        self.name_group.set_description(GLib.markup_escape_text(text))
        self._allow_opening(self.open_button.get_sensitive())

    def _find_other_with_the_name(self) -> str | None:
        name = self.name.get_text()
        return next((other for other in self._others if is_same_name(other, name)), None)

    def _allow_opening(self, allowed: bool) -> None:
        super()._allow_opening(allowed)
        named = bool(clean_name(self.name.get_text())) and not self._find_other_with_the_name()
        self.save_button.set_sensitive(allowed and named)

    @property
    def _is_same_source(self) -> bool:
        choice = self._profile.choice
        return (self.agents.value, self.origins.value) == (choice.agent, choice.origin)

    def _on_ollama_models(self, query: int, models: list[InstalledModel] | None, error: str | None) -> None:
        if models is None and self._is_same_source:
            # With Ollama stopped, the rest of the profile can still change.
            models = [InstalledModel(self._profile.choice.model, 0)]
        super()._on_ollama_models(query, models, error)

    def _on_details(self, query: int, details: ModelDetails | None, error: str | None) -> None:
        choice = self._profile.choice
        if details is None and query == self._query and self.models.value == choice.model:
            self._context_tokens = choice.context_tokens
            self._show_efforts(tuple(dict.fromkeys((None, choice.effort))))
        else:
            super()._on_details(query, details, error)

    def _show_efforts(self, efforts: Efforts) -> None:
        super()._show_efforts(efforts)
        self._warn()

    def _show_directory(self, directory: str) -> None:
        super()._show_directory(directory)
        self._warn()

    def _warn(self) -> None:
        missing = self._list_missing()
        self.banner.set_title(GLib.markup_escape_text(" ".join(missing)))
        self.banner.set_revealed(bool(missing))

    def _list_missing(self) -> list[str]:
        choice = self._profile.choice
        texts = []
        if choice.agent not in self.agents.values:
            texts.append(f"{labels.AGENTS[choice.agent]} não está mais instalado.")
        if self.directory == choice.directory and not Path(choice.directory).is_dir():
            texts.append(f"A pasta {choice.directory} não existe mais.")
        texts += [
            f"A pasta adicional {folder} não existe mais."
            for folder in choice.extra_directories
            if not Path(folder).is_dir()
        ]
        if self._is_same_source and self.models.values and choice.model not in self.models.values:
            texts.append(f"O modelo {choice.model} não está mais disponível.")
        elif self.models.value == choice.model and self._lacks_effort():
            texts.append(f"O raciocínio “{labels.name_effort(choice.effort)}” não está mais disponível.")
        return texts

    def _lacks_effort(self) -> bool:
        efforts = self.efforts.values
        return self._is_same_source and bool(efforts) and self._profile.choice.effort not in efforts

    def _on_save(self, _button: Gtk.Button) -> None:
        name = clean_name(self.name.get_text())
        try:
            self._profiles.update(Profile(self._profile.id, name, self._read_choice()))
        except sqlite3.Error as error:
            show_toast(self.toasts, f"Não foi possível salvar o perfil: {error}")
            return
        self._on_profile_saved()
        self.close()
