import json
import os

import pytest

from tests.support.agents import ready
from tests.support.gtk import find_window, wait_until
from tests.support.user_unit import SYSTEMCTL, UserUnit
from tropeiro.domain.agent import Agent
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.database import open_database
from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.shortcut import Shortcut
from tropeiro.infrastructure.systemd import SystemdService
from tropeiro.ui.agent_window import AgentWindow
from tropeiro.ui.application import Application
from tropeiro.ui.main_window import Backend, MainWindow

LEVELS = [{"effort": "low"}, {"effort": "ultra"}]
SHOWN = {"slug": "gpt-a", "display_name": "GPT-A", "visibility": "list"}
CATALOG = {"models": [{**SHOWN, "supported_reasoning_levels": LEVELS}, {"slug": "b", "visibility": "hide"}]}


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
        shortcut=Shortcut(tmp_path / "applications" / "tropeiro.desktop"),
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


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "my project 'x'"
    folder.mkdir()
    return folder


@pytest.fixture
def terminal(tmp_path, monkeypatch):
    """Puts the fake programs before the real ones and returns what the terminal received."""
    programs, record = tmp_path / "bin", tmp_path / "terminal.txt"
    programs.mkdir()
    (tmp_path / "catalog.json").write_text(json.dumps(CATALOG))
    write = f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{record}.tmp'; mv '{record}.tmp' '{record}'\n"
    (programs / "tilix").write_text(write)
    for agent in Agent:
        (programs / agent).write_text(
            f"#!/bin/sh\n[ \"$1\" = debug ] && exec cat '{tmp_path}/catalog.json'\n"
            'pwd; printf \'%s\\n\' "$*" "$ANTHROPIC_BASE_URL" "[$CLAUDE_CODE_USE_VERTEX]"\n'
        )
    for program in programs.iterdir():
        program.chmod(0o755)
    monkeypatch.setenv("PATH", f"{programs}:{os.environ['PATH']}")

    def read():
        assert wait_until(record.exists)
        lines = record.read_text().splitlines()
        record.unlink()
        return lines

    return read


@pytest.fixture
def open_agents(window, terminal):
    opened = []

    def open_window():
        assert wait_until(lambda: find_window(AgentWindow) is None)
        window.agent_row.emit("activated")
        opened.append(find_window(AgentWindow))
        assert ready(opened[-1])
        return opened[-1]

    yield open_window
    for agents in opened:
        agents.close()
