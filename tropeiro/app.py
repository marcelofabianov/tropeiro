"""Composes the application and reads the command line."""

import sys

from tropeiro.domain.launch import build_plan
from tropeiro.infrastructure.agent_launcher import (
    ENTER_AGENT_FLAG,
    become_agent,
    extend_path,
    installed_agents,
    open_in_terminal,
)
from tropeiro.infrastructure.choice_store import ChoiceStore
from tropeiro.infrastructure.database import open_database
from tropeiro.infrastructure.ollama_api import DEFAULT_URL
from tropeiro.ui.application import Application

OPEN_LAST_AGENT_FLAG = "--open-last-agent"


def main(arguments: list[str]) -> int:
    extend_path()
    if ENTER_AGENT_FLAG in arguments:
        return enter_agent()
    if OPEN_LAST_AGENT_FLAG in arguments and open_last_agent():
        return 0
    return Application().run([])


def open_last_agent() -> bool:
    """Without a saved choice, or on failure, the caller opens the window instead."""
    choice = ChoiceStore(open_database()).load().last
    return choice is not None and open_in_terminal(choice) is None


def enter_agent() -> int:
    """Runs inside the terminal and only returns on failure."""
    choice = ChoiceStore(open_database()).load().last
    if not choice or choice.agent not in installed_agents():
        print("Escolha o agente no Tropeiro e confira se ele está instalado.", file=sys.stderr)
        return 1
    try:
        become_agent(build_plan(choice, DEFAULT_URL), choice.directory)
    except OSError as error:
        print(f"Não foi possível abrir o agente: {error}", file=sys.stderr)
    return 1
