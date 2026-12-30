"""Chooses a coding agent, how to open it and where."""

import sqlite3
from collections.abc import Callable
from functools import partial
from pathlib import Path

from gi.repository import Adw, Gio, GLib, Gtk

from tropeiro.domain.agent import (
    Agent,
    Origin,
    Session,
    accepts_worktree,
    extra_directory_permissions_for,
    origins_for,
    permissions_for,
    sessions_for,
)
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.model import InstalledModel, ModelDetails
from tropeiro.domain.place import Place
from tropeiro.domain.reasoning import CLAUDE_ACCOUNT_MODELS, AccountModel, Efforts, ollama_efforts
from tropeiro.infrastructure.agent_launcher import (
    LaunchFailure,
    installed_agents,
    installed_places,
    is_in_git,
    open_agent,
)
from tropeiro.infrastructure.background import answer_later
from tropeiro.infrastructure.choice_store import ChoiceStore, SavedChoices
from tropeiro.infrastructure.codex_catalog import list_codex_models
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.profile_store import ProfileStore
from tropeiro.ui import labels
from tropeiro.ui.extra_directories_row import ExtraDirectoriesRow
from tropeiro.ui.profile_dialog import ProfileDialog
from tropeiro.ui.recent_directories_button import RecentDirectoriesButton
from tropeiro.ui.widgets import ChoiceRow, close_on_escape, show_toast, with_header

_SPACING = 18
_BUTTON_SPACING = 12


class AgentWindow(Adw.Window):
    def __init__(
        self,
        parent: Gtk.Window,
        api: OllamaApi,
        store: ChoiceStore,
        profiles: ProfileStore,
        on_profile_saved: Callable[[], None],
    ) -> None:
        super().__init__(
            title="Abrir agente", transient_for=parent, modal=True, default_width=580, default_height=720
        )
        self._api = api
        self._store = store
        self._profiles = profiles
        self._on_profile_saved = on_profile_saved
        self._saved = self._load_saved()
        self._context_tokens: int | None = None
        self._account_efforts: dict[str | None, Efforts] = {}
        self._query = 0  # discards answers to choices that have already changed
        self.directory = self._start_directory()
        self._create_rows()
        self._create_buttons()
        self._build()
        self._show_agents()

    def _load_saved(self) -> SavedChoices:
        return self._store.load()

    def _start_directory(self) -> str:
        return str(Path.home())

    def _create_rows(self) -> None:
        self.agents = ChoiceRow("Agente", self._on_agent_changed)
        self.origins = ChoiceRow("Modelos", self._on_origin_changed)
        self.models = ChoiceRow("Modelo", self._on_model_changed)
        self.efforts = ChoiceRow("Raciocínio")
        self.permissions = ChoiceRow("Permissões", self._explain)
        self.sessions = ChoiceRow("Conversa", self._explain)
        self.directory_row = Adw.ActionRow(title="Pasta", activatable=True, use_markup=False)
        self.recent = RecentDirectoriesButton(self._store.load_recent_directories(), self._show_directory)
        self.directory_row.add_suffix(self.recent)
        self.directory_row.add_suffix(Gtk.Image(icon_name="folder-open-symbolic"))
        self.directory_row.connect("activated", self._pick_directory)
        self.extra = ExtraDirectoriesRow(self._pick_extra_directory, self._show_destination)
        self.worktree = Adw.SwitchRow(title="Cópia separada (worktree)")
        self.places = ChoiceRow("Abrir em", self._explain_place)

    def _create_buttons(self) -> None:
        self.save_button = Gtk.Button(label="Salvar como perfil", sensitive=False)
        self.save_button.add_css_class("pill")
        self.save_button.connect("clicked", self._on_save)
        self.open_button = Gtk.Button(label="Abrir", sensitive=False)
        self.open_button.add_css_class("pill")
        self.open_button.add_css_class("suggested-action")
        self.open_button.connect("clicked", self._open)

    def _build(self) -> None:
        self.choices = Adw.PreferencesGroup()
        choice_rows = (self.agents, self.origins, self.models, self.efforts, self.permissions, self.sessions)
        for row in (*choice_rows, self.directory_row, self.extra, self.worktree, self.places):
            self.choices.add(row)
        footer = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=_SPACING,
            margin_top=_SPACING,
            margin_bottom=_SPACING,
            margin_start=_SPACING,
            margin_end=_SPACING,
        )
        self.destination = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        footer.append(self.destination)
        buttons = Gtk.Box(spacing=_BUTTON_SPACING, halign=Gtk.Align.CENTER)
        buttons.append(self.save_button)
        buttons.append(self.open_button)
        footer.append(buttons)
        page = Adw.PreferencesPage()
        for group in self._list_groups():
            page.add(group)
        self.toasts = Adw.ToastOverlay(child=page)
        self.view = with_header(self.toasts)
        self.view.add_bottom_bar(footer)  # where the content goes must be visible without scrolling
        self.set_content(self.view)
        close_on_escape(self)

    def _list_groups(self) -> list[Adw.PreferencesGroup]:
        return [self.choices]

    @property
    def _previous(self) -> LaunchChoice | None:
        """What was saved for the chosen agent."""
        return self._saved.by_agent.get(self.agents.value)

    def _show_agents(self) -> None:
        installed = installed_agents()
        if not installed:
            names = ", ".join(labels.AGENTS.values())
            self.destination.set_text(f"Nenhum agente instalado ({names}).")
            return
        self.agents.fill([(labels.AGENTS[agent], agent) for agent in installed], self._saved.last_agent)
        self._on_agent_changed()

    def _on_agent_changed(self) -> None:
        agent, previous = self.agents.value, self._previous
        has_previous = previous and Path(previous.directory).is_dir()
        self._show_directory(previous.directory if has_previous else self.directory)
        extra = previous.extra_directories if previous else ()
        self.extra.fill([directory for directory in extra if Path(directory).is_dir()])
        self.worktree.set_active(bool(previous and previous.worktree))
        origins = [(labels.name_origin(agent, origin), origin) for origin in origins_for(agent)]
        self.origins.fill(origins, previous and previous.origin)
        sessions = [(labels.describe_session(agent, item)[0], item) for item in sessions_for(agent)]
        self.sessions.fill(sessions, previous and previous.session)
        self._show_places(previous and previous.place)
        self._show_permissions(previous and previous.permission)
        self.load_models()

    def _show_places(self, previous: Place | None) -> None:
        installed = installed_places()
        # Changing it in silence would open the agent where the user did not choose.
        removed = [previous] if previous and previous not in installed else []
        items = [(labels.name_place(place, place in installed), place) for place in installed + removed]
        self.places.fill(items, previous)
        self._explain_place()

    def _explain_place(self) -> None:
        self.places.set_subtitle(labels.describe_place(self.places.value))

    def _on_origin_changed(self) -> None:
        self._show_permissions(self.permissions.value)
        self.load_models()

    def _show_permissions(self, current: object) -> None:
        agent = self.agents.value
        allowed = permissions_for(agent, self.origins.value)
        self.permissions.fill([(labels.describe_permission(agent, p)[0], p) for p in allowed], current)
        self._explain()

    def _explain(self) -> None:
        agent = self.agents.value
        self.permissions.set_subtitle(labels.describe_permission(agent, self.permissions.value)[1])
        self.sessions.set_subtitle(labels.describe_session(agent, self.sessions.value)[1])
        accepted = extra_directory_permissions_for(agent)
        self.extra.set_visible(bool(accepted))
        self.extra.set_sensitive(self.permissions.value in accepted)
        self.extra.set_subtitle(labels.describe_extra_directories(agent, self.permissions.value))
        self._show_worktree()
        self._show_destination()

    def _show_worktree(self) -> None:
        agent, session, in_git = self.agents.value, self.sessions.value, is_in_git(self.directory)
        self.worktree.set_visible(accepts_worktree(agent, Session.NEW))
        self.worktree.set_sensitive(in_git and accepts_worktree(agent, session))
        self.worktree.set_subtitle(labels.describe_worktree(agent, session, in_git))

    def _start_query(self) -> int:
        """Blocks opening until the answer arrives and returns the number that identifies it."""
        self._query += 1
        self._context_tokens = None
        self._allow_opening(False)
        self.efforts.set_sensitive(False)
        self.destination.set_text("")
        return self._query

    def load_models(self) -> None:
        query = self._start_query()
        self.models.set_sensitive(False)
        if self.origins.value is Origin.OLLAMA:
            self._api.list_installed(partial(self._on_ollama_models, query))
        elif self.agents.value is Agent.CLAUDE:
            self._on_account_models(query, CLAUDE_ACCOUNT_MODELS)
        else:
            list_codex_models(partial(self._on_account_models, query))

    def _on_ollama_models(self, query: int, models: list[InstalledModel] | None, _error: str | None) -> None:
        if query != self._query:
            return
        if models:
            self._show_models([(name, name) for name in sorted(model.name for model in models)])
        elif models is None:
            self.destination.set_text("O Ollama não respondeu. Inicie-o para usar os modelos locais.")
        else:
            self.destination.set_text("Nenhum modelo instalado no Ollama.")

    def _on_account_models(self, query: int, models: tuple[AccountModel, ...]) -> None:
        if query == self._query:
            self._account_efforts = {model.id: model.efforts for model in models}
            self._show_models([(model.name or labels.ACCOUNT_DEFAULT_MODEL, model.id) for model in models])

    def _show_models(self, items: list[tuple[str, str | None]]) -> None:
        self.models.fill(items, self._previous and self._previous.model)
        self._on_model_changed()

    def _on_model_changed(self) -> None:
        query = self._start_query()
        if self.origins.value is Origin.ACCOUNT:
            self._show_efforts(self._account_efforts[self.models.value])
        else:
            self._api.read_details(self.models.value, partial(self._on_details, query))

    def _on_details(self, query: int, details: ModelDetails | None, _error: str | None) -> None:
        if query == self._query:
            details = details or ModelDetails()
            self._context_tokens = details.context_tokens
            self._show_efforts(ollama_efforts(details, self.agents.value))

    def _show_efforts(self, efforts: Efforts) -> None:
        items = [(labels.name_effort(effort), effort) for effort in efforts]
        self.efforts.fill(items, self._previous and self._previous.effort)
        self._allow_opening(True)
        self._show_destination()

    def _show_destination(self) -> None:
        if self.open_button.get_sensitive():  # until then there may be a warning in its place
            agent, origin, extra = self.agents.value, self.origins.value, self._extra_directories
            text = labels.describe_destination(agent, origin, self._context_tokens, bool(extra))
            self.destination.set_text(text)

    @property
    def _extra_directories(self) -> tuple[str, ...]:
        """What was added stays on the window when the permission does not accept it."""
        if self.permissions.value not in extra_directory_permissions_for(self.agents.value):
            return ()
        return tuple(directory for directory in self.extra.directories if directory != self.directory)

    def _allow_opening(self, allowed: bool) -> None:
        self.open_button.set_sensitive(allowed)
        self.save_button.set_sensitive(allowed)

    def _pick_directory(self, _row: Adw.ActionRow) -> None:
        self._ask_directory("Pasta do projeto", self._show_directory)

    def _pick_extra_directory(self) -> None:
        self._ask_directory("Pasta adicional", self.add_extra_directory)

    def add_extra_directory(self, directory: str) -> None:
        if directory != self.directory:
            self.extra.add(directory)

    def _ask_directory(self, title: str, on_pick: Callable[[str], None]) -> None:
        folder = Gio.File.new_for_path(self.directory)
        dialog = Gtk.FileDialog(title=title, initial_folder=folder)
        dialog.select_folder(self, None, partial(self._on_directory_picked, on_pick))

    def _on_directory_picked(
        self, on_pick: Callable[[str], None], dialog: Gtk.FileDialog, task: Gio.AsyncResult
    ) -> None:
        try:
            directory = dialog.select_folder_finish(task).get_path()
        except GLib.Error:
            return  # canceled
        if directory:
            on_pick(directory)

    def _show_directory(self, directory: str) -> None:
        self.directory = directory
        self.directory_row.set_subtitle(directory)
        self._show_worktree()

    def _on_save(self, _button: Gtk.Button) -> None:
        existing = [profile.name for profile in self._profiles.load()]
        ProfileDialog(Path(self.directory).name, existing, self._save_profile).present(self)

    def _save_profile(self, name: str) -> None:
        try:
            self._profiles.save(name, self._read_choice())
        except sqlite3.Error as error:
            show_toast(self.toasts, f"Não foi possível salvar o perfil: {error}")
            return
        show_toast(self.toasts, f"O perfil {name} foi salvo.")
        self._on_profile_saved()

    def _read_choice(self) -> LaunchChoice:
        return LaunchChoice(
            agent=self.agents.value,
            origin=self.origins.value,
            directory=self.directory,
            model=self.models.value,
            effort=self.efforts.value,
            permission=self.permissions.value,
            session=self.sessions.value,
            context_tokens=self._context_tokens,
            extra_directories=self._extra_directories,
            worktree=self.worktree.get_active() and self.worktree.get_sensitive(),
            place=self.places.value,
        )

    def _open(self, _button: Gtk.Button) -> None:
        choice = self._read_choice()
        try:
            self._store.save(choice)
        except sqlite3.Error as error:
            show_toast(self.toasts, f"Não foi possível salvar as escolhas: {error}")
            return
        self._saved = self._store.load()
        self._show_opening(True)
        answer_later(partial(open_agent, choice), partial(self._on_opened, choice))

    def _on_opened(self, choice: LaunchChoice, failure: LaunchFailure | None, error: str | None) -> None:
        self._show_opening(False)
        if failure or error:
            text = labels.describe_failure(failure or LaunchFailure.PLACE_FAILED, choice)
            show_toast(self.toasts, text)
        else:
            self.close()

    def _show_opening(self, opening: bool) -> None:
        self.open_button.set_label("Abrindo…" if opening else "Abrir")
        self.choices.set_sensitive(not opening)
        self._allow_opening(not opening)
