import pytest

from tests.support.gtk import wait_until
from tests.support.user_unit import SYSTEMCTL, UserUnit
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.database import open_database
from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.systemd import SystemdService
from tropeiro.ui.application import Application
from tropeiro.ui.main_window import Backend, MainWindow


@pytest.fixture(scope="session")
def session_unit():
    unit = UserUnit()
    yield unit
    unit.remove()


@pytest.fixture
def unit(session_unit):
    session_unit.reset()
    return session_unit


@pytest.fixture(scope="session")
def app():
    application = Application(application_id=None)
    application.register(None)
    return application


@pytest.fixture(autouse=True)
def no_gtk_warnings(capfd):
    yield
    errors = capfd.readouterr().err
    assert "WARNING" not in errors
    assert "CRITICAL" not in errors


@pytest.fixture
def backend(ollama, unit, tmp_path):
    return Backend(
        service=SystemdService(unit.name, SYSTEMCTL),
        journal=ServiceJournal(unit.name, ("journalctl", "--user")),
        api=OllamaApi(ollama.url),
        site=LibrarySite(ollama.url),
        database=open_database(tmp_path / "data" / "tropeiro" / "tropeiro.db"),
    )


@pytest.fixture
def window(app, backend):
    main = MainWindow(app, backend)
    main.present()
    assert wait_until(lambda: main.state is ServiceState.INACTIVE and main.boot_switch.get_sensitive())
    yield main
    for model in list(backend.downloads.active):
        backend.downloads.cancel(model)
    assert wait_until(lambda: not backend.downloads.active)
    dialog = main.get_visible_dialog()
    if dialog:
        dialog.force_close()
    main.close()


@pytest.fixture
def running_window(window, ollama):
    window.toggle_button.emit("clicked")
    assert wait_until(lambda: not window.busy and len(window.loaded.rows) == len(ollama.loaded))
    return window
