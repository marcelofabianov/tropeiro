"""Start, stop and restart, with a temporary service of the user."""

import pytest

from tests.support.gtk import let_pass, wait_until
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.systemd import SystemdService

pytestmark = pytest.mark.integration


def click_and_get_dialog(window, button):
    button.emit("clicked")
    assert wait_until(lambda: window.get_visible_dialog() is not None)
    return window.get_visible_dialog()


def test_stopped_window(window):
    assert window.toggle_button.get_label() == "Iniciar"
    assert not window.restart_button.get_visible()
    assert not window.models_row.get_sensitive()
    assert not window.loaded.get_visible()
    assert window.agent_row.get_sensitive()


def test_start_blocks_a_second_click(window, unit):
    window.toggle_button.emit("clicked")
    assert not window.toggle_button.get_sensitive()
    assert wait_until(lambda: window.state is ServiceState.ACTIVE)
    assert unit.active


def test_canceling_keeps_it_running(running_window, unit):
    pid = unit.pid
    dialog = click_and_get_dialog(running_window, running_window.toggle_button)
    assert dialog.get_default_response() == "cancel"
    dialog.close()
    assert wait_until(lambda: running_window.get_visible_dialog() is None)
    assert not running_window.busy
    assert unit.pid == pid


def test_confirming_stops(running_window, unit):
    dialog = click_and_get_dialog(running_window, running_window.toggle_button)
    assert "mimo-code:latest" in dialog.get_body()
    dialog.emit("response", "confirm")
    assert wait_until(lambda: running_window.state is ServiceState.INACTIVE)
    assert not unit.active
    assert not running_window.loaded.rows


def test_without_loaded_models_it_acts_at_once(running_window, unit, ollama):
    ollama.loaded.clear()
    assert wait_until(lambda: running_window.loaded.models == [])
    pid = unit.pid
    running_window.restart_button.emit("clicked")
    assert wait_until(lambda: not running_window.busy and running_window.state is ServiceState.ACTIVE)
    assert unit.pid not in (pid, "0")
    assert wait_until(lambda: running_window.loaded.models == [])
    running_window.toggle_button.emit("clicked")
    assert wait_until(lambda: running_window.state is ServiceState.INACTIVE)
    assert not unit.active


def test_restart_asks_first(running_window, unit):
    pid = unit.pid
    dialog = click_and_get_dialog(running_window, running_window.restart_button)
    assert dialog.get_heading() == "Reiniciar o Ollama?"
    assert unit.pid == pid
    dialog.emit("response", "confirm")
    assert running_window.page.get_title() == "Reiniciando…"
    assert not running_window.restart_button.get_sensitive()
    assert wait_until(lambda: not running_window.busy and running_window.state is ServiceState.ACTIVE)
    assert unit.pid not in (pid, "0")


def test_follows_changes_made_outside(window, unit):
    unit.systemctl("start", unit.name)
    assert wait_until(lambda: window.state is ServiceState.ACTIVE and window.loaded.rows)
    unit.systemctl("stop", unit.name)
    assert wait_until(lambda: window.state is ServiceState.INACTIVE and not window.loaded.rows)


def test_systemd_error_returns_to_the_real_state(window, backend):
    real = backend.service
    backend.service = SystemdService("does-not-exist-test.service", real.systemctl)
    window.start()
    backend.service = real
    assert wait_until(lambda: not window.busy and window.state is ServiceState.INACTIVE)


def test_silent_api_still_asks_before_stopping(window, ollama):
    ollama.close()
    window.toggle_button.emit("clicked")
    assert wait_until(lambda: window.state is ServiceState.ACTIVE)
    let_pass(0.5)
    assert window.loaded.models is None
    assert window.loaded.get_visible()
    dialog = click_and_get_dialog(window, window.toggle_button)
    assert "Não foi possível saber" in dialog.get_body()


def test_boot_switch_changes_only_the_boot(window, unit):
    window.boot_switch.set_active(True)
    assert not window.boot_switch.get_sensitive()
    assert not window.toggle_button.get_sensitive()
    assert wait_until(lambda: not window.busy and window.boot_switch.get_sensitive())
    assert unit.enabled
    assert not unit.active
    unit.systemctl("disable", unit.name)
    assert wait_until(lambda: not window.boot_switch.get_active())


def test_denied_password_returns_the_switch(window, backend, unit):
    real = backend.service
    denied = ("sh", "-c", "echo Access denied >&2; exit 1")
    backend.service = SystemdService(unit.name, denied)
    window.boot_switch.set_active(True)
    backend.service = real
    assert wait_until(lambda: not window.busy and window.boot_switch.get_sensitive())
    assert not window.boot_switch.get_active()
    assert not unit.enabled
