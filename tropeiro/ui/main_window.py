"""Controls the Ollama service and leads to the other windows."""

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial

from gi.repository import Adw, GLib, Gtk

from tropeiro.domain.agent import Origin
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.model import LoadedModel
from tropeiro.domain.profile import Profile
from tropeiro.domain.service import ServiceState, ServiceStatus
from tropeiro.infrastructure.agent_launcher import LaunchFailure, open_agent
from tropeiro.infrastructure.background import answer_later
from tropeiro.infrastructure.catalog_store import CatalogStore
from tropeiro.infrastructure.choice_store import ChoiceStore
from tropeiro.infrastructure.database import open_database
from tropeiro.infrastructure.gpu import Gpu
from tropeiro.infrastructure.hardware import read_hardware
from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.infrastructure.model_downloads import ModelDownloads
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.process import CommandResult, OnResult
from tropeiro.infrastructure.profile_store import ProfileStore
from tropeiro.infrastructure.shortcut import Shortcut
from tropeiro.infrastructure.systemd import SystemdService
from tropeiro.ui.agent_window import AgentWindow
from tropeiro.ui.downloads_group import DownloadsGroup
from tropeiro.ui.gpu_group import GpuGroup
from tropeiro.ui.labels import PLACES, SERVICE_STATES, describe_failure, list_menu_actions
from tropeiro.ui.library_window import LibraryWindow
from tropeiro.ui.loaded_models_group import LoadedModelsGroup
from tropeiro.ui.log_window import LogWindow
from tropeiro.ui.models_window import ModelsWindow
from tropeiro.ui.profile_window import ProfileWindow
from tropeiro.ui.profiles_group import ProfilesGroup
from tropeiro.ui.widgets import confirm_destructive, link_row, show_toast, with_header

_REFRESH_SECONDS = 2
_BUTTON_SPACING = 12
_GROUP_SPACING = 24
_STOP_STYLE = "destructive-action"
_START_STYLE = "suggested-action"


@dataclass
class Backend:
    """What the windows need from outside. The tests replace the parts."""

    service: SystemdService = field(default_factory=SystemdService)
    journal: ServiceJournal = field(default_factory=ServiceJournal)
    api: OllamaApi = field(default_factory=OllamaApi)
    gpu: Gpu = field(default_factory=Gpu)
    site: LibrarySite = field(default_factory=LibrarySite)
    database: sqlite3.Connection = field(default_factory=open_database)
    shortcut: Shortcut = field(default_factory=Shortcut)

    def __post_init__(self) -> None:
        self.hardware = read_hardware(self.gpu)
        self.choices = ChoiceStore(self.database)
        self.profiles = ProfileStore(self.database)
        self.catalog = CatalogStore(self.database)
        self.downloads = ModelDownloads(self.api.url)


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, backend: Backend) -> None:
        super().__init__(application=app, title="Tropeiro", default_width=360, default_height=935)
        self.backend = backend
        self.state = ServiceState.UNKNOWN
        self.busy = False  # an action on the service is in progress
        self._reading_status = False
        self._reading_models = False
        self._create_buttons()
        self._create_rows()
        self._build()
        self._show_state(ServiceState.UNKNOWN)
        self._refresh()
        self._timer = GLib.timeout_add_seconds(_REFRESH_SECONDS, self._refresh)
        self.connect("close-request", self._on_close)

    def _create_buttons(self) -> None:
        self.toggle_button = Gtk.Button(sensitive=False)
        self.toggle_button.add_css_class("pill")
        self.toggle_button.connect("clicked", self._toggle)
        self.restart_button = Gtk.Button(label="Reiniciar", visible=False)
        self.restart_button.add_css_class("pill")
        self.restart_button.connect("clicked", lambda _button: self._confirm_interruption(self.restart))

    def _create_rows(self) -> None:
        self.boot_switch = Adw.SwitchRow(title="Ligar junto com o computador", sensitive=False)
        self._boot_signal = self.boot_switch.connect("notify::active", self._on_boot_switched)
        self.models_row = link_row("Modelos instalados", self._open_models)
        self.models_row.set_sensitive(False)
        # Available with Ollama stopped: the library can be browsed anyway.
        self.library_row = link_row("Instalar modelos", self._open_library)
        self.log_row = link_row("Ver logs", lambda: LogWindow(self, self.backend.journal).present())
        # Always available: with a model of the account, the agent does not need Ollama.
        self.agent_row = link_row("Abrir agente", self._open_agent)

    def _build(self) -> None:
        self.page = Adw.StatusPage()
        self.page.add_css_class("compact")
        self.toasts = Adw.ToastOverlay(child=self.page)
        self.gpu_group = GpuGroup()
        self.downloads_group = DownloadsGroup(self.backend.downloads)
        self._finished_signal = self.backend.downloads.connect("finished", self._on_download_finished)
        self.loaded = LoadedModelsGroup(self.backend.api, partial(show_toast, self.toasts), self._read_models)
        self.profiles_group = ProfilesGroup(
            self._open_profile, self._edit_profile, self._confirm_delete_profile
        )
        self.profiles_group.show_profiles(self.backend.profiles.load())
        buttons = Gtk.Box(spacing=_BUTTON_SPACING, halign=Gtk.Align.CENTER)
        buttons.append(self.toggle_button)
        buttons.append(self.restart_button)
        service_group = Adw.PreferencesGroup(title="Serviço")
        for row in (self.boot_switch, self.models_row, self.library_row, self.log_row, self.agent_row):
            service_group.add(row)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=_GROUP_SPACING)
        for part in (
            buttons,
            self.downloads_group,
            self.profiles_group,
            service_group,
            self.gpu_group,
            self.loaded,
        ):
            content.append(part)
        self.page.set_child(content)
        self.set_content(with_header(self.toasts))

    def _on_close(self, _window: Gtk.Window) -> bool:
        if self.backend.downloads.active:
            body = "O download para agora. Para continuar de onde parou, instale o mesmo modelo de novo."
            confirm_destructive(self, "Fechar o Tropeiro?", body, "Fechar", self._close_canceling)
            return True
        GLib.source_remove(self._timer)
        self.backend.downloads.disconnect(self._finished_signal)
        self.downloads_group.stop()
        return False

    def _close_canceling(self) -> None:
        for model in list(self.backend.downloads.active):
            self.backend.downloads.cancel(model)
        self.get_application().quit()

    def _on_download_finished(self, _downloads: ModelDownloads, model: str, error: str) -> None:
        message = f"Não foi possível instalar {model}: {error}" if error else f"{model} foi instalado."
        show_toast(self.toasts, message)

    def _open_library(self) -> None:
        backend = self.backend
        LibraryWindow(
            self, backend.api, backend.site, backend.catalog, backend.downloads, backend.hardware
        ).present()

    def _open_models(self) -> None:
        ModelsWindow(self, self.backend.api, lambda: set(self.loaded.names)).present()

    def _open_agent(self) -> None:
        backend = self.backend
        AgentWindow(self, backend.api, backend.choices, backend.profiles, self._on_profiles_changed).present()

    def _edit_profile(self, profile: Profile) -> None:
        backend = self.backend
        ProfileWindow(
            self, backend.api, backend.choices, backend.profiles, profile, self._on_profiles_changed
        ).present()

    def _on_profiles_changed(self) -> None:
        profiles = self.backend.profiles.load()
        self.profiles_group.show_profiles(profiles)
        try:
            self.backend.shortcut.update(list_menu_actions(profiles))
        except OSError as error:
            show_toast(self.toasts, f"Não foi possível atualizar o menu do GNOME: {error}")

    def _open_profile(self, profile: Profile) -> None:
        if profile.choice.origin is Origin.OLLAMA and self.state is not ServiceState.ACTIVE:
            show_toast(self.toasts, "Este perfil usa um modelo local. Inicie o Ollama para abri-lo.")
            return
        try:
            self.backend.choices.save(profile.choice)  # it becomes the last launch
        except sqlite3.Error as error:
            show_toast(self.toasts, f"Não foi possível abrir o perfil: {error}")
            return
        if profile.choice.place.may_be_slow:
            show_toast(self.toasts, f"Abrindo no {PLACES[profile.choice.place]}…")
        answer_later(partial(open_agent, profile.choice), partial(self._on_opened, profile.choice))

    def _on_opened(self, choice: LaunchChoice, failure: LaunchFailure | None, error: str | None) -> None:
        if failure or error:
            show_toast(self.toasts, describe_failure(failure or LaunchFailure.PLACE_FAILED, choice))

    def _confirm_delete_profile(self, profile: Profile) -> None:
        body = f"{profile.name} sai da lista e do menu. A pasta do projeto e as conversas não são apagadas."
        confirm_destructive(self, "Apagar o perfil?", body, "Apagar", lambda: self._delete_profile(profile))

    def _delete_profile(self, profile: Profile) -> None:
        try:
            self.backend.profiles.delete(profile.id)
        except sqlite3.Error as error:
            show_toast(self.toasts, f"Não foi possível apagar o perfil: {error}")
            return
        self._on_profiles_changed()

    def _refresh(self) -> bool:
        self.read_status()
        self.gpu_group.show_usage(self.backend.gpu.read())
        return GLib.SOURCE_CONTINUE

    def read_status(self) -> None:
        if not self.busy and not self._reading_status:
            self._reading_status = True
            self.backend.service.read_status(self._on_status)

    def _on_status(self, status: ServiceStatus) -> None:
        self._reading_status = False
        if not self.busy:
            self._show_state(status.state)
            self._show_boot(status.starts_on_boot)
            self._read_models()

    def _show_boot(self, starts_on_boot: bool | None) -> None:
        # Without the block, showing what systemd says would count as a click.
        self.boot_switch.handler_block(self._boot_signal)
        self.boot_switch.set_active(bool(starts_on_boot))
        self.boot_switch.handler_unblock(self._boot_signal)
        self.boot_switch.set_sensitive(starts_on_boot is not None)

    def _on_boot_switched(self, switch: Adw.SwitchRow, _property: object) -> None:
        self.busy = True
        self._show_state(self.state)
        self.backend.service.set_start_on_boot(switch.get_active(), self._on_action_done)

    def _read_models(self) -> None:
        if self.state is ServiceState.ACTIVE and not self._reading_models:
            self._reading_models = True
            self.backend.api.list_loaded(self._on_models)

    def _on_models(self, models: list[LoadedModel] | None, _error: str | None) -> None:
        self._reading_models = False
        if self.state is ServiceState.ACTIVE:  # it may have stopped in the meantime
            self.loaded.show_models(models)

    def _show_state(self, state: ServiceState) -> None:
        self.state = state
        active = state is ServiceState.ACTIVE
        title, description = SERVICE_STATES[state]
        self.page.set_title(title)
        self.page.set_description(description)
        self.loaded.set_visible(active)
        if not active:
            self.loaded.show_models(None)
        self._show_toggle(state)
        self.restart_button.set_visible(active or state is ServiceState.RESTARTING)
        self.restart_button.set_sensitive(not self.busy)
        self.models_row.set_sensitive(active and not self.busy)
        if self.busy:
            self.boot_switch.set_sensitive(False)

    def _show_toggle(self, state: ServiceState) -> None:
        stops = state.can_stop or state is ServiceState.RESTARTING
        self.toggle_button.set_label("Parar" if stops else "Iniciar")
        self.toggle_button.remove_css_class(_START_STYLE if stops else _STOP_STYLE)
        self.toggle_button.add_css_class(_STOP_STYLE if stops else _START_STYLE)
        self.toggle_button.set_sensitive(not self.busy and (state.can_stop or state.can_start))

    def _toggle(self, _button: Gtk.Button) -> None:
        if self.state.can_stop:
            self._confirm_interruption(self.stop)
        else:
            self.start()

    def start(self) -> None:
        self._act(ServiceState.ACTIVATING, self.backend.service.start)

    def stop(self) -> None:
        self._act(ServiceState.DEACTIVATING, self.backend.service.stop)

    def restart(self) -> None:
        self._act(ServiceState.RESTARTING, self.backend.service.restart)

    def _confirm_interruption(self, action: Callable[[], None]) -> None:
        """Asks first when the action could cut an answer short."""
        downloading = bool(self.backend.downloads.active)
        if not downloading and (self.state is not ServiceState.ACTIVE or self.loaded.models == []):
            action()
            return
        body = "Não foi possível saber se há modelos em uso. Uma resposta em andamento seria interrompida."
        if self.loaded.names:
            names = ", ".join(self.loaded.names)
            body = f"Na memória: {names}. Se houver uma resposta em andamento, ela será interrompida."
        if downloading:
            body = "Há um modelo sendo instalado, e o download será interrompido."
        verb = "Parar" if action == self.stop else "Reiniciar"
        confirm_destructive(self, f"{verb} o Ollama?", body, verb, action)

    def _act(self, transition: ServiceState, action: Callable[[OnResult], None]) -> None:
        if self.busy:
            return
        self.busy = True
        self._show_state(transition)
        action(self._on_action_done)

    def _on_action_done(self, result: CommandResult) -> None:
        self.busy = False
        if not result.ok:
            message = result.error.splitlines()[0] if result.error else "O comando não foi concluído."
            show_toast(self.toasts, message)
        self.read_status()
