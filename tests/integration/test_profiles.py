"""Profiles: saving, opening, deleting and the menu of GNOME."""

import os
import shlex
import shutil
import subprocess
import sys

import pytest

from tests.support.agents import choose
from tests.support.gtk import wait_until
from tropeiro import app as command_line
from tropeiro.domain.agent import Agent, Origin, Permission
from tropeiro.domain.launch import LaunchChoice
from tropeiro.infrastructure import terminals
from tropeiro.infrastructure.agent_launcher import ENTRY_POINT
from tropeiro.infrastructure.shortcut import Shortcut
from tropeiro.ui.labels import list_menu_actions

pytestmark = pytest.mark.integration


@pytest.fixture
def cloud(project):
    return LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(project), "opus", permission=Permission.PLAN)


@pytest.fixture
def show(window, backend):
    def save(name, choice):
        backend.profiles.save(name, choice)
        window._on_profiles_changed()
        return window.profiles_group.rows[name]

    return save


def answer(window, response):
    assert wait_until(window.get_visible_dialog)
    window.get_visible_dialog().emit("response", response)
    window.get_visible_dialog().force_close()
    assert wait_until(lambda: window.get_visible_dialog() is None)


def test_saves_what_is_on_the_window(window, open_agents, backend, cloud, project):
    backend.shortcut.install([])
    assert not window.profiles_group.get_visible()
    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    choose(agents, agents.origins, Origin.ACCOUNT)
    choose(agents, agents.models, "opus")
    choose(agents, agents.permissions, Permission.PLAN)
    agents.directory = str(project)
    agents.save_button.emit("clicked")
    assert wait_until(agents.get_visible_dialog)
    assert agents.get_visible_dialog().name.get_text() == project.name
    answer(agents, "save")
    (profile,) = backend.profiles.load()
    assert (profile.name, profile.choice) == (project.name, cloud)
    assert window.profiles_group.get_visible()
    assert f"Name={project.name} (nuvem)" in backend.shortcut.file.read_text()
    assert backend.choices.load().last is None


def test_the_name_is_required_and_replacing_is_announced(open_agents, backend, cloud):
    backend.profiles.save("Site", cloud)
    agents = open_agents()
    agents.save_button.emit("clicked")
    assert wait_until(agents.get_visible_dialog)
    dialog = agents.get_visible_dialog()
    dialog.name.set_text("  ")
    assert not dialog.get_response_enabled("save")
    dialog.name.set_text("site")
    assert dialog.get_response_label("save") == "Substituir"
    assert "Site já existe" in dialog.get_body()
    dialog.name.set_text("other")
    assert dialog.get_response_label("save") == "Salvar"
    answer(agents, "cancel")
    assert [profile.name for profile in backend.profiles.load()] == ["Site"]


def test_opens_in_the_terminal(show, terminal, backend, cloud):
    row, *_ = show("Site <b>&", cloud)
    assert row.get_title() == "Site <b>&"
    row.emit("activated")
    assert terminal()[0] == f"--working-directory={cloud.directory}"
    assert backend.choices.load().last == cloud


def test_a_local_profile_needs_ollama(show, terminal, backend, project, monkeypatch):
    opened = []
    monkeypatch.setattr("tropeiro.ui.main_window.open_agent", opened.append)
    row, *_ = show("local", LaunchChoice(Agent.CLAUDE, Origin.OLLAMA, str(project), "q:1"))
    row.emit("activated")
    assert opened == []
    assert backend.choices.load().last is None


def test_a_failure_is_explained(show, window, terminal, cloud, monkeypatch):
    messages = []
    monkeypatch.setattr("tropeiro.ui.main_window.show_toast", lambda _overlay, text: messages.append(text))
    monkeypatch.setattr(terminals, "TERMINALS", {"no-such-terminal": None})
    row, *_ = show("Site", cloud)
    row.emit("activated")
    assert wait_until(lambda: messages)
    assert "Nenhum terminal encontrado" in messages[0]


def test_deletes_after_confirming(show, window, backend, cloud):
    backend.shortcut.install([])
    *_, button = show("Site", cloud)
    button.emit("clicked")
    answer(window, "cancel")
    assert backend.profiles.load()
    button.emit("clicked")
    answer(window, "confirm")
    assert backend.profiles.load() == []
    assert not window.profiles_group.get_visible()
    assert "Site" not in backend.shortcut.file.read_text()


def test_the_menu_file_is_valid(tmp_path):
    shortcut = Shortcut(tmp_path / "new" / "a.desktop")
    shortcut.install([(3, "100% \\n; [x] é"), (7, "b")])
    content = shortcut.file.read_text()
    assert "Actions=last-agent;profile-3;profile-7;\n" in content
    assert "Name=100% \\\\n; [x] é\n" in content
    assert content.count("--open-profile 3\n") == 1
    if shutil.which("desktop-file-validate"):
        checked = subprocess.run(["desktop-file-validate", shortcut.file], capture_output=True, check=False)
        assert checked.returncode == 0, checked.stdout


def test_the_menu_of_another_folder_is_not_touched(tmp_path):
    shortcut = Shortcut(tmp_path / "a.desktop")
    shortcut.update([(1, "a")])
    assert not shortcut.file.exists()
    shortcut.file.write_text('Exec="/other/scripts/tropeiro"\n')
    shortcut.update([(1, "a")])
    assert shortcut.file.read_text() == 'Exec="/other/scripts/tropeiro"\n'


def run_entry_point(data, *arguments):
    return subprocess.run(
        [sys.executable, "-B", ENTRY_POINT, *arguments],
        capture_output=True,
        text=True,
        env={**os.environ, "XDG_DATA_HOME": str(data)},
        timeout=15,
        check=False,
    )


def test_the_menu_opens_the_profile(terminal, backend, cloud, tmp_path):
    backend.profiles.save("Site", cloud)
    (profile,) = backend.profiles.load()
    data = tmp_path / "data"
    result = run_entry_point(data, "--install-shortcut")
    file = data / "applications" / "io.github.marcelofabianov.Tropeiro.desktop"
    assert result.stdout.strip() == str(file)
    assert file.read_text().count("Site (nuvem)") == len(list_menu_actions([profile]))
    assert run_entry_point(data, "--open-profile", str(profile.id)).returncode == 0
    assert terminal()[0] == f"--working-directory={cloud.directory}"
    assert backend.choices.load().last == cloud


def test_each_terminal_opens_its_own_profile(terminal, backend, cloud, project, tmp_path):
    """The second profile is opened before the first terminal gets to run."""
    backend.profiles.save("a local", LaunchChoice(Agent.CLAUDE, Origin.OLLAMA, str(project), "q:1"))
    backend.profiles.save("b cloud", cloud)
    commands = []
    for profile in backend.profiles.load():
        assert run_entry_point(tmp_path / "data", "--open-profile", str(profile.id)).returncode == 0
        commands.append(shlex.split(terminal()[1].removeprefix("--command=")))
    env = {**os.environ, "XDG_DATA_HOME": str(tmp_path / "data")}
    local, account = (
        subprocess.run(command, capture_output=True, text=True, env=env, timeout=15, check=False)
        for command in commands
    )
    assert local.stdout.splitlines()[1:3] == ["--model q:1", "http://127.0.0.1:11434"]
    assert account.stdout.splitlines()[1] == "--model opus --permission-mode plan"


@pytest.mark.parametrize("values", [[], ["x"], ["99"]])
def test_an_unknown_profile_leads_to_the_window(backend, monkeypatch, values):
    monkeypatch.setattr(command_line, "open_database", lambda: backend.database)
    assert command_line.pick_profile(values) is None
