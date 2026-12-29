"""Composes the application and reads the command line."""

import sys
from contextlib import suppress

from tropeiro.domain.launch import LaunchPlan, build_plan
from tropeiro.infrastructure.agent_launcher import (
    ENTER_AGENT_FLAG,
    become_agent,
    extend_path,
    installed_agents,
    open_in_terminal,
    run_agent,
)
from tropeiro.infrastructure.choice_store import ChoiceStore, decode_choice
from tropeiro.infrastructure.database import open_database
from tropeiro.infrastructure.ollama_api import DEFAULT_URL
from tropeiro.infrastructure.profile_store import ProfileStore
from tropeiro.infrastructure.shortcut import OPEN_PROFILE_FLAG, Shortcut
from tropeiro.ui.application import Application
from tropeiro.ui.labels import list_menu_actions

OPEN_LAST_AGENT_FLAG = "--open-last-agent"
INSTALL_SHORTCUT_FLAG = "--install-shortcut"


def main(arguments: list[str]) -> int:
    extend_path()
    if ENTER_AGENT_FLAG in arguments:
        return enter_agent(values_after(ENTER_AGENT_FLAG, arguments))
    if OPEN_LAST_AGENT_FLAG in arguments and open_last_agent():
        return 0
    if INSTALL_SHORTCUT_FLAG in arguments:
        return install_shortcut()
    if OPEN_PROFILE_FLAG in arguments and open_profile(values_after(OPEN_PROFILE_FLAG, arguments)):
        return 0
    return Application().run([])


def values_after(flag: str, arguments: list[str]) -> list[str]:
    return arguments[arguments.index(flag) + 1 :]


def install_shortcut() -> int:
    shortcut = Shortcut()
    shortcut.install(list_menu_actions(ProfileStore(open_database()).load()))
    print(shortcut.file)
    return 0


def open_profile(values: list[str]) -> bool:
    """Without the profile, or on failure, the caller opens the window instead."""
    database = open_database()
    profile = ProfileStore(database).find(int(values[0])) if values and values[0].isdecimal() else None
    if not profile:
        return False
    ChoiceStore(database).save(profile.choice)  # it becomes the last launch
    return open_in_terminal(profile.choice) is None


def open_last_agent() -> bool:
    """Without a saved choice, or on failure, the caller opens the window instead."""
    choice = ChoiceStore(open_database()).load().last
    return choice is not None and open_in_terminal(choice) is None


def enter_agent(values: list[str]) -> int:
    """Runs inside the terminal. Without a worktree, it only returns on failure."""
    choice = decode_choice(values[0]) if values else None
    if not choice or choice.agent not in installed_agents():
        print("Escolha o agente no Tropeiro e confira se ele está instalado.", file=sys.stderr)
        return 1
    plan = build_plan(choice, DEFAULT_URL)
    try:
        if choice.worktree:
            return enter_worktree(plan, choice.directory)
        become_agent(plan, choice.directory)
    except OSError as error:
        print(f"Não foi possível abrir o agente: {error}", file=sys.stderr)
    return 1


def enter_worktree(plan: LaunchPlan, directory: str) -> int:
    code = run_agent(plan, directory)
    if code:
        print(
            "\nO agente terminou com erro. Se ele ainda não confia nesta pasta, abra-o uma vez sem a cópia "
            "separada e aceite confiar.\nPressione Enter para fechar.",
            file=sys.stderr,
        )
        with suppress(EOFError, KeyboardInterrupt):
            input()
    return code
