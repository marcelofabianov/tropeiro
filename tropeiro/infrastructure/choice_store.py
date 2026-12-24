"""Keeps the last choice made for each agent."""

import sqlite3
from dataclasses import asdict, dataclass, field

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice

_COLUMNS = "agent, origin, directory, model, effort, permission, session, context_tokens"
_SAVE = f"""
    REPLACE INTO agent_choice ({_COLUMNS})
    VALUES (:agent, :origin, :directory, :model, :effort, :permission, :session, :context_tokens)
"""
_LOAD = f"SELECT {_COLUMNS} FROM agent_choice ORDER BY sequence"


@dataclass(frozen=True)
class SavedChoices:
    last_agent: Agent | None = None
    by_agent: dict[Agent, LaunchChoice] = field(default_factory=dict)

    @property
    def last(self) -> LaunchChoice | None:
        return self.by_agent.get(self.last_agent)


class ChoiceStore:
    def __init__(self, database: sqlite3.Connection) -> None:
        self._database = database

    def load(self) -> SavedChoices:
        choices = [choice for row in self._database.execute(_LOAD) if (choice := _parse_choice(row))]
        last_agent = choices[-1].agent if choices else None
        return SavedChoices(last_agent, {choice.agent: choice for choice in choices})

    def save(self, choice: LaunchChoice) -> None:
        with self._database:
            self._database.execute(_SAVE, asdict(choice))


def _parse_choice(row: sqlite3.Row) -> LaunchChoice | None:
    """A choice that this version does not accept is ignored: the user just chooses again."""
    try:
        typed = {
            "agent": Agent(row["agent"]),
            "origin": Origin(row["origin"]),
            "permission": Permission(row["permission"]),
            "session": Session(row["session"]),
        }
        return LaunchChoice(**{**dict(row), **typed})
    except ValueError:
        return None
