"""Agent window and entry point, with fake programs that write down how they were called."""

import json
import os
import subprocess
import sys

import pytest

from tests.support.fake_ollama import MARKUP, PLAIN, THINKER
from tests.support.gtk import find_window, wait_until
from tropeiro import app as command_line
from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice
from tropeiro.infrastructure import agent_launcher
from tropeiro.infrastructure.agent_launcher import ENTRY_POINT, LaunchFailure
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.agent_window import AgentWindow

pytestmark = pytest.mark.integration

LEVELS = [{"effort": "low"}, {"effort": "ultra"}]
SHOWN = {"slug": "gpt-a", "display_name": "GPT-A", "visibility": "list"}
CATALOG = {"models": [{**SHOWN, "supported_reasoning_levels": LEVELS}, {"slug": "b", "visibility": "hide"}]}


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


def ready(agents):
    return wait_until(agents.open_button.get_sensitive)


def choose(agents, row, value):
    row.set_selected(row.values.index(value))
    assert ready(agents)


def saved_claude(project):
    return LaunchChoice(
        Agent.CLAUDE, Origin.OLLAMA, str(project), THINKER, "on", Permission.PLAN, Session.NEW, 65536
    )


def test_starts_with_opencode_and_only_local_models(open_agents):
    agents = open_agents()
    assert agents.agents.value is Agent.OPENCODE
    assert agents.origins.values == [Origin.OLLAMA]
    assert agents.models.values == [THINKER, PLAIN, MARKUP]


def test_changing_the_model_waits_for_its_efforts(open_agents):
    agents = open_agents()
    agents.models.set_selected(agents.models.values.index(PLAIN))
    assert not agents.open_button.get_sensitive()
    assert ready(agents)
    assert not agents.efforts.get_sensitive()
    assert "não define o contexto" in agents.destination.get_text()


def test_quick_changes_end_with_the_last_one(open_agents):
    agents = open_agents()
    agents.models.set_selected(agents.models.values.index(MARKUP))
    choose(agents, agents.models, THINKER)
    assert agents.efforts.values == [None, "none", "on"]


def test_opens_saves_and_remembers(open_agents, terminal, backend, project):
    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    assert Permission.AUTO not in agents.permissions.values
    choose(agents, agents.efforts, "on")
    choose(agents, agents.permissions, Permission.PLAN)
    assert "plano" in agents.permissions.get_subtitle()
    agents.directory = str(project)
    agents.open_button.emit("clicked")
    folder, command = terminal()
    assert folder == f"--working-directory={project}"
    assert command.endswith("scripts/tropeiro --enter-agent")
    assert backend.choices.load().last == saved_claude(project)

    agents = open_agents()
    rows = (agents.agents, agents.models, agents.efforts, agents.permissions)
    assert [row.value for row in rows] == [Agent.CLAUDE, THINKER, "on", Permission.PLAN]
    assert agents.directory == str(project)


def test_account_warns_about_the_cloud(open_agents):
    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    assert agents.origins.value is Origin.OLLAMA
    choose(agents, agents.origins, Origin.ACCOUNT)
    assert agents.models.values == [None, "fable", "opus", "sonnet", "haiku"]
    assert "enviado à Anthropic" in agents.destination.get_text()


def test_codex_offers_the_catalog_and_each_agent_keeps_its_choice(open_agents, terminal, backend, project):
    backend.choices.save(saved_claude(project))
    agents = open_agents()
    choose(agents, agents.agents, Agent.CODEX)
    assert agents.permissions.value is Permission.DEFAULT
    choose(agents, agents.origins, Origin.ACCOUNT)
    choose(agents, agents.models, "gpt-a")
    assert agents.efforts.values == [None, "low", "ultra"]
    agents.open_button.emit("clicked")
    terminal()
    saved = backend.choices.load()
    assert saved.last_agent is Agent.CODEX
    assert saved.by_agent[Agent.CLAUDE] == saved_claude(project)

    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    assert (agents.permissions.value, agents.efforts.value) == (Permission.PLAN, "on")


def test_account_works_without_ollama(open_agents):
    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    agents._api = OllamaApi("http://127.0.0.1:9")
    agents.load_models()
    assert wait_until(lambda: "não respondeu" in agents.destination.get_text())
    assert not agents.open_button.get_sensitive()
    choose(agents, agents.origins, Origin.ACCOUNT)


def test_without_a_terminal_the_window_stays(open_agents, monkeypatch):
    agents = open_agents()
    monkeypatch.setattr(agent_launcher, "TERMINALS", {"no-such-terminal": None})
    agents.open_button.emit("clicked")
    assert find_window(AgentWindow) is agents


def test_missing_folder_or_agent_is_reported(terminal, monkeypatch):
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/does/not/exist")
    assert agent_launcher.open_in_terminal(choice) is LaunchFailure.DIRECTORY_MISSING
    monkeypatch.setenv("PATH", "/does/not/exist")
    assert agent_launcher.open_in_terminal(choice) is LaunchFailure.AGENT_MISSING


def run_entry_point(flag, data):
    return subprocess.run(
        [sys.executable, "-B", ENTRY_POINT, flag],
        capture_output=True,
        text=True,
        env={**os.environ, "XDG_DATA_HOME": str(data), "CLAUDE_CODE_USE_VERTEX": "1"},
        timeout=15,
        check=False,
    )


def test_entry_point_becomes_the_agent(terminal, backend, project, tmp_path):
    backend.choices.save(saved_claude(project))
    result = run_entry_point("--enter-agent", tmp_path / "data")
    options = f"--model {THINKER} --effort high --permission-mode plan"
    assert result.stdout.splitlines() == [str(project), options, "http://127.0.0.1:11434", "[]"]


def test_entry_point_repeats_the_last_launch(terminal, backend, project, tmp_path):
    backend.choices.save(saved_claude(project))
    assert run_entry_point("--open-last-agent", tmp_path / "data").returncode == 0
    assert terminal()[0] == f"--working-directory={project}"


def test_entering_without_a_choice_explains(terminal, tmp_path):
    result = run_entry_point("--enter-agent", tmp_path)
    assert result.returncode == 1
    assert "Escolha o agente" in result.stderr


def test_folder_deleted_before_entering_explains(terminal, backend, monkeypatch, capfd):
    backend.choices.save(LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/does/not/exist"))
    monkeypatch.setattr(command_line, "open_database", lambda: backend.database)
    assert command_line.main(["--enter-agent"]) == 1
    assert "Não foi possível abrir o agente" in capfd.readouterr().err
