"""Agent window and entry point, with fake programs that write down how they were called."""

import os
import shlex
import subprocess
import sys

import pytest

from tests.support.agents import choose, ready
from tests.support.fake_ollama import MARKUP, PLAIN, THINKER
from tests.support.gtk import find_window, wait_until
from tropeiro import app as command_line
from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice
from tropeiro.infrastructure import agent_launcher, terminals
from tropeiro.infrastructure.agent_launcher import ENTRY_POINT, LaunchFailure
from tropeiro.infrastructure.choice_store import decode_choice, encode_choice
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.agent_window import AgentWindow

pytestmark = pytest.mark.integration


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
    *_, flag, choice = shlex.split(command)
    assert (flag, decode_choice(choice)) == ("--enter-agent", saved_claude(project))
    assert backend.choices.load().last == saved_claude(project)

    agents = open_agents()
    rows = (agents.agents, agents.models, agents.efforts, agents.permissions)
    assert [row.value for row in rows] == [Agent.CLAUDE, THINKER, "on", Permission.PLAN]
    assert agents.directory == str(project)


def test_a_recent_folder_is_chosen_in_the_list(open_agents, terminal, backend, project, tmp_path):
    other = tmp_path / "<b>other & more"
    other.mkdir()
    for folder in (project, other):
        backend.choices.save(LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(folder)))
    agents = open_agents()
    assert agents.recent.get_visible()
    assert list(agents.recent.rows) == [str(other), str(project)]
    assert agents.recent.rows[str(other)].get_title() == other.name
    agents.recent.rows[str(project)].emit("activated")
    assert agents.directory_row.get_subtitle() == str(project)
    agents.open_button.emit("clicked")
    assert terminal()[0] == f"--working-directory={project}"
    assert backend.choices.load_recent_directories() == [str(project), str(other)]


def test_without_recent_folders_there_is_no_list(open_agents):
    assert not open_agents().recent.get_visible()


def test_extra_folders_are_opened_and_remembered(open_agents, terminal, backend, project, tmp_path):
    library, docs = tmp_path / "<b>library", tmp_path / "docs"
    library.mkdir()
    docs.mkdir()
    agents = open_agents()
    assert not agents.extra.get_visible()  # opencode
    choose(agents, agents.agents, Agent.CLAUDE)
    choose(agents, agents.origins, Origin.ACCOUNT)
    agents.directory = str(project)
    for folder in (library, docs, library, project):
        agents.add_extra_directory(str(folder))
    assert agents.extra.directories == (str(library), str(docs))
    assert "pastas adicionais" in agents.destination.get_text()
    agents.open_button.emit("clicked")
    terminal()
    assert backend.choices.load().last.extra_directories == (str(library), str(docs))

    docs.rmdir()
    agents = open_agents()
    assert agents.extra.directories == (str(library),)
    agents.extra.rows[str(library)][1].emit("clicked")
    assert agents.extra.directories == ()
    assert "pastas adicionais" not in agents.destination.get_text()


def test_leaving_the_account_for_an_agent_without_one(open_agents):
    agents = open_agents()
    choose(agents, agents.agents, Agent.CLAUDE)
    choose(agents, agents.origins, Origin.ACCOUNT)
    choose(agents, agents.agents, Agent.OPENCODE)
    assert agents.origins.value is Origin.OLLAMA
    assert "Local" in agents.destination.get_text()


def test_codex_needs_a_permission_that_writes(open_agents, terminal, backend, project, tmp_path):
    agents = open_agents()
    choose(agents, agents.agents, Agent.CODEX)
    assert agents.extra.get_visible()
    assert not agents.extra.get_sensitive()
    assert "Gravar na pasta" in agents.extra.get_subtitle()
    choose(agents, agents.permissions, Permission.WORKSPACE)
    assert agents.extra.get_sensitive()
    agents.directory = str(project)
    agents.add_extra_directory(str(tmp_path))
    choose(agents, agents.permissions, Permission.READ_ONLY)
    agents.open_button.emit("clicked")
    terminal()
    assert backend.choices.load().last.extra_directories == ()


def test_a_worktree_needs_git_and_a_new_session(open_agents, terminal, backend, project, tmp_path):
    (tmp_path / "plain").mkdir()
    (project / ".git").mkdir()
    (project / "sub").mkdir()
    for folder in (tmp_path / "plain", project / "sub"):
        backend.choices.save(LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(folder)))
    agents = open_agents()
    assert agents.worktree.get_sensitive()
    agents.recent.rows[str(tmp_path / "plain")].emit("activated")
    assert not agents.worktree.get_sensitive()
    assert "Git" in agents.worktree.get_subtitle()
    agents.recent.rows[str(project / "sub")].emit("activated")
    agents.worktree.set_active(True)
    choose(agents, agents.sessions, Session.CONTINUE)
    assert not agents.worktree.get_sensitive()
    assert "conversa nova" in agents.worktree.get_subtitle()
    assert not agents._read_choice().worktree
    choose(agents, agents.sessions, Session.NEW)
    agents.open_button.emit("clicked")
    terminal()
    assert backend.choices.load().last.worktree

    agents = open_agents()
    assert agents.worktree.get_active()
    choose(agents, agents.agents, Agent.OPENCODE)
    assert not agents.worktree.get_visible()
    assert not agents._read_choice().worktree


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
    monkeypatch.setattr(terminals, "TERMINALS", {"no-such-terminal": None})
    agents.open_button.emit("clicked")
    assert not agents.open_button.get_sensitive()  # a second click would open it twice
    assert ready(agents)
    assert find_window(AgentWindow) is agents


def test_missing_folder_or_agent_is_reported(terminal, monkeypatch):
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/does/not/exist")
    assert agent_launcher.open_agent(choice) is LaunchFailure.DIRECTORY_MISSING
    monkeypatch.setenv("PATH", "/does/not/exist")
    assert agent_launcher.open_agent(choice) is LaunchFailure.AGENT_MISSING


def test_a_missing_extra_folder_is_reported(terminal, project):
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(project), extra_directories=("/does/not/exist",))
    assert agent_launcher.open_agent(choice) is LaunchFailure.EXTRA_DIRECTORY_MISSING


def test_a_worktree_without_git_is_reported(terminal, project):
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(project), worktree=True)
    assert agent_launcher.open_agent(choice) is LaunchFailure.GIT_MISSING


@pytest.mark.parametrize(("code", "explains"), [(0, False), (1, True)])
def test_a_worktree_that_fails_keeps_the_terminal_open(terminal, project, tmp_path, code, explains):
    """Claude Code refuses a folder that is not trusted yet, and the terminal would close."""
    agent = tmp_path / "bin" / "claude"
    agent.write_text(f'#!/bin/sh\npwd; echo "$1"; exit {code}\n')
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(project), worktree=True)
    result = run_entry_point(tmp_path / "data", "--enter-agent", encode_choice(choice))
    assert result.stdout.splitlines()[:2] == [str(project), "--worktree"]
    assert result.returncode == code
    assert ("aceite confiar" in result.stderr) is explains


def run_entry_point(data, *arguments):
    return subprocess.run(
        [sys.executable, "-B", ENTRY_POINT, *arguments],
        capture_output=True,
        text=True,
        env={**os.environ, "XDG_DATA_HOME": str(data), "CLAUDE_CODE_USE_VERTEX": "1"},
        timeout=15,
        check=False,
    )


def test_entry_point_becomes_the_agent(terminal, project, tmp_path):
    result = run_entry_point(tmp_path / "data", "--enter-agent", encode_choice(saved_claude(project)))
    options = f"--model {THINKER} --effort high --permission-mode plan"
    assert result.stdout.splitlines() == [str(project), options, "http://127.0.0.1:11434", "[]"]


def test_entry_point_repeats_the_last_launch(terminal, backend, project, tmp_path):
    backend.choices.save(saved_claude(project))
    assert run_entry_point(tmp_path / "data", "--open-last-agent").returncode == 0
    assert terminal()[0] == f"--working-directory={project}"


@pytest.mark.parametrize("values", [[], ["x"], ["[]"], ["{}"], ['{"agent": "removed"}']])
def test_entering_without_a_valid_choice_explains(terminal, backend, project, tmp_path, values):
    backend.choices.save(saved_claude(project))  # the last launch is not a substitute
    result = run_entry_point(tmp_path / "data", "--enter-agent", *values)
    assert result.returncode == 1
    assert "Escolha o agente" in result.stderr


def test_folder_deleted_before_entering_explains(terminal, capfd):
    choice = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/does/not/exist")
    assert command_line.main(["--enter-agent", encode_choice(choice)]) == 1
    assert "Não foi possível abrir o agente" in capfd.readouterr().err
