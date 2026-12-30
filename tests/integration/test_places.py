"""Where the agent opens: terminals, Herdr and Orca, all of them fake."""

import json
import shlex

import pytest
from gi.repository import GLib

from tests.support.agents import choose, ready
from tests.support.fake_places import option
from tests.support.gtk import find_window, wait_until
from tropeiro import app as command_line
from tropeiro.domain.agent import Agent, Origin
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.place import Place
from tropeiro.infrastructure import agent_launcher, herdr, orca, terminals
from tropeiro.infrastructure.agent_launcher import LaunchFailure, open_agent
from tropeiro.infrastructure.choice_store import decode_choice
from tropeiro.ui.agent_window import AgentWindow
from tropeiro.ui.application import NOTICE_ACTION, Application
from tropeiro.ui.main_window import MainWindow

pytestmark = pytest.mark.integration

REAL_HAS_WINDOW = herdr.has_window


@pytest.fixture
def choice_for(project):
    def build(place):
        return LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(project), place=place)

    return build


@pytest.fixture
def messages(monkeypatch):
    shown = []
    for module in ("agent_window", "main_window", "application"):
        monkeypatch.setattr(f"tropeiro.ui.{module}.show_toast", lambda _overlay, text: shown.append(text))
    return shown


def assert_enters(command, choice):
    *_, flag, value = command
    assert (flag, decode_choice(value)) == ("--enter-agent", choice)


@pytest.mark.parametrize("place", [Place.GHOSTTY, Place.PTYXIS])
def test_opens_only_in_the_chosen_terminal(places, choice_for, project, place):
    assert open_agent(choice_for(place)) is None
    lines = places.read_terminal(place)
    assert f"--working-directory={project}" in lines
    assert_enters(lines, choice_for(place))
    assert places.opened_terminals() == []


def test_automatic_uses_the_first_terminal(places, choice_for, project):
    assert open_agent(choice_for(Place.AUTOMATIC)) is None
    assert places.read_terminal("tilix")[0] == f"--working-directory={project}"
    assert places.opened_terminals() == []


def test_herdr_gets_a_workspace_for_the_folder(places, choice_for, project):
    places.show_in_herdr([{"cwd": f"{project}-other", "workspace_id": "w1"}, {"workspace_id": "w2"}])
    assert open_agent(choice_for(Place.HERDR)) is None
    *_, create, run = places.calls("herdr")
    assert create[:2] == ["workspace", "create"]
    assert (option(create, "--cwd"), option(create, "--label")) == (str(project), project.name)
    assert "--focus" in create
    assert run[:3] == ["pane", "run", "w7:p1"]
    assert_enters(shlex.split(run[3]), choice_for(Place.HERDR))
    assert places.opened_terminals() == []


def test_herdr_adds_a_tab_to_the_workspace_of_the_folder(places, choice_for, project):
    places.show_in_herdr([{"cwd": "/", "workspace_id": "w1"}, {"cwd": str(project), "workspace_id": "w2"}])
    assert open_agent(choice_for(Place.HERDR)) is None
    *_, create, run = places.calls("herdr")
    assert create[:2] == ["tab", "create"]
    assert (option(create, "--workspace"), option(create, "--cwd")) == ("w2", str(project))
    assert run[:3] == ["pane", "run", "w7:p1"]


def test_herdr_without_a_window_opens_in_a_terminal_first(places, choice_for, monkeypatch):
    places.stop_herdr()
    monkeypatch.setattr(herdr, "has_window", lambda: False)
    assert open_agent(choice_for(Place.HERDR)) is None
    assert places.read_terminal()[1] == "--command=herdr"
    assert places.calls("herdr")[-1][:2] == ["pane", "run"]


def test_without_terminals_only_an_open_herdr_or_orca_works(places, choice_for, monkeypatch):
    monkeypatch.setattr(terminals, "TERMINALS", {})
    assert open_agent(choice_for(Place.AUTOMATIC)) is LaunchFailure.TERMINAL_MISSING
    assert open_agent(choice_for(Place.HERDR)) is None
    assert open_agent(choice_for(Place.ORCA)) is None
    monkeypatch.setattr(herdr, "has_window", lambda: False)
    assert open_agent(choice_for(Place.HERDR)) is LaunchFailure.TERMINAL_MISSING


def test_orca_opens_the_folder_that_it_already_has(places, choice_for, project, monkeypatch):
    for name in ("ORCA_ENVIRONMENT", "ORCA_PAIRING_CODE"):  # they lead to another computer
        monkeypatch.setenv(name, "remote")
    assert open_agent(choice_for(Place.ORCA)) is None
    start, _show, create = places.calls("orca-ide")
    assert start[0] == "open"
    assert create[:2] == ["terminal", "create"]
    assert option(create, "--worktree") == f"path:{project}"
    assert "--focus" in create
    assert_enters(shlex.split(option(create, "--command")), choice_for(Place.ORCA))


@pytest.mark.parametrize(("has_git", "kind"), [(True, "git"), (False, "folder")])
def test_orca_registers_a_new_folder(places, choice_for, project, has_git, kind):
    if has_git:
        (project / ".git").mkdir()
    places.answer("orca-ide", {"worktree show": "fails"})
    assert open_agent(choice_for(Place.ORCA)) is None
    *_, add, create = places.calls("orca-ide")
    assert add[:2] == ["repo", "add"]
    assert (option(add, "--path"), option(add, "--kind")) == (str(project), kind)
    assert create[:2] == ["terminal", "create"]


@pytest.mark.parametrize(
    ("place", "answers"),
    [
        (Place.HERDR, {"workspace create": "fails"}),
        (Place.HERDR, {"workspace create": {"result": {}}}),
        (Place.HERDR, {"api snapshot": "not json"}),
        (Place.HERDR, {"pane run": "fails"}),
        (Place.ORCA, {"open": "fails"}),
        (Place.ORCA, {"worktree show": "fails", "repo add": "fails"}),
        (Place.ORCA, {"terminal create": "fails"}),
    ],
)
def test_a_place_that_refuses_is_reported(places, choice_for, monkeypatch, place, answers):
    monkeypatch.setattr(herdr, "_START_SECONDS", 0.3)
    places.answer(place, answers)
    assert open_agent(choice_for(place)) is LaunchFailure.PLACE_FAILED
    assert places.opened_terminals() == []


def test_a_place_that_does_not_answer_is_reported(places, choice_for, tmp_path, monkeypatch):
    (tmp_path / "bin" / "orca-ide").write_text("#!/bin/sh\nexec sleep 9\n")
    monkeypatch.setattr(orca, "_START_SECONDS", 0.2)
    assert open_agent(choice_for(Place.ORCA)) is LaunchFailure.PLACE_FAILED


@pytest.mark.parametrize("place", [Place.GHOSTTY, Place.HERDR, Place.ORCA])
def test_a_removed_place_does_not_open_elsewhere(places, choice_for, monkeypatch, place):
    monkeypatch.setattr(agent_launcher, "is_installed", lambda item: item is not place)
    assert open_agent(choice_for(place)) is LaunchFailure.PLACE_MISSING
    assert places.opened_terminals() == []


def test_a_window_of_herdr_is_told_from_its_server(tmp_path):
    def add(pid, *arguments):
        (tmp_path / pid).mkdir()
        (tmp_path / pid / "cmdline").write_bytes(b"\0".join(map(str.encode, arguments)) + b"\0")

    (tmp_path / "version").touch()
    (tmp_path / "99").mkdir()  # a process that has just ended
    add("1", "/home/me/.local/bin/herdr", "server")
    add("2", "herdr", "api", "snapshot")
    add("3", "vim", "herdr")
    assert not REAL_HAS_WINDOW(tmp_path)
    add("4", "herdr")
    assert REAL_HAS_WINDOW(tmp_path)


def test_the_window_offers_what_is_installed_and_remembers(open_agents, places, backend, project):
    agents = open_agents()
    assert agents.places.values == list(Place)
    assert agents.places.value is Place.AUTOMATIC
    assert "Tilix" in agents.places.get_subtitle()
    agents.places.set_selected(agents.places.values.index(Place.ORCA))
    assert "lista de projetos" in agents.places.get_subtitle()
    choose(agents, agents.places, Place.GHOSTTY)
    agents.directory = str(project)
    agents.open_button.emit("clicked")
    places.read_terminal("ghostty")
    assert backend.choices.load().last.place is Place.GHOSTTY
    assert open_agents().places.value is Place.GHOSTTY


def test_the_window_warns_about_a_removed_place(open_agents, backend, choice_for, messages, monkeypatch):
    backend.choices.save(choice_for(Place.HERDR))
    monkeypatch.setattr(agent_launcher, "is_installed", lambda item: item is not Place.HERDR)
    agents = open_agents()
    assert agents.places.value is Place.HERDR
    assert agents.places.items[-1][0] == "Herdr (não encontrado)"
    agents.open_button.emit("clicked")
    assert ready(agents)
    assert find_window(AgentWindow) is agents
    assert messages == ["Herdr não foi encontrado. Escolha outro em “Abrir em”."]


def test_a_profile_opens_in_its_place(window, backend, places, choice_for, messages):
    backend.profiles.save("Site", choice_for(Place.ORCA))
    window._on_profiles_changed()
    row, *_ = window.profiles_group.rows["Site"]
    assert "Orca" in row.get_tooltip_text()
    row.emit("activated")
    assert wait_until(lambda: places.calls("orca-ide")[-1:] and places.calls("orca-ide")[-1][0] == "terminal")
    assert messages == ["Abrindo no Orca…"]


def test_the_menu_opens_the_profile_in_its_place(places, backend, choice_for, monkeypatch):
    backend.profiles.save("Site", choice_for(Place.GHOSTTY))
    (profile,) = backend.profiles.load()
    monkeypatch.setattr(command_line, "open_database", lambda: backend.database)
    assert command_line.main(["--open-profile", str(profile.id)]) == 0
    assert_enters(places.read_terminal("ghostty"), choice_for(Place.GHOSTTY))


def test_the_menu_explains_a_failure_in_the_window(places, backend, choice_for, monkeypatch):
    backend.choices.save(choice_for(Place.ORCA))
    places.answer("orca-ide", {"open": "fails"})
    notices = []
    monkeypatch.setattr(command_line, "open_database", lambda: backend.database)
    monkeypatch.setattr(Application, "open_window", lambda _app, notice: notices.append(notice) or 0)
    assert command_line.main(["--open-last-agent"]) == 0
    assert notices == ["Orca não respondeu. Confira se ele abre e tente de novo."]


def test_the_notice_reaches_the_window(window, app, messages):
    app.activate_action(NOTICE_ACTION, GLib.Variant("s", "a & b"))
    assert wait_until(lambda: messages == ["a & b"])


def test_the_command_is_the_same_everywhere(places, choice_for):
    """What protects a local project must not depend on the place."""
    for place in Place:
        assert open_agent(choice_for(place)) is None
    terminal = shlex.split(places.read_terminal("tilix")[1].removeprefix("--command="))
    herdr_command = shlex.split(places.calls("herdr")[-1][3])
    orca_command = shlex.split(option(places.calls("orca-ide")[-1], "--command"))
    assert terminal[:-1] == herdr_command[:-1] == orca_command[:-1]
    for command in (terminal, herdr_command, orca_command):
        assert json.loads(command[-1])["origin"] == "account"


def test_a_notice_before_the_window_waits_for_it(app, backend, messages, monkeypatch):
    monkeypatch.setattr("tropeiro.ui.application.Backend", lambda: backend)
    monkeypatch.setattr(app, "run", lambda _arguments: app.do_activate() or 0)
    assert app.open_window("late") == 0
    assert messages == ["late"]
    app.do_activate()
    assert messages == ["late"]  # only once
    (window,) = [window for window in app.get_windows() if isinstance(window, MainWindow)]
    window.close()


def test_a_terminal_that_does_not_start_is_an_error(monkeypatch):
    monkeypatch.setattr(terminals, "TERMINALS", {"no-such-terminal": lambda _folder, command: command})
    with pytest.raises(terminals.PlaceError):
        terminals.open_terminal("/", ["true"], "no-such-terminal")
