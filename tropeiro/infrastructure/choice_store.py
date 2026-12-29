"""Keeps the last choice made for each agent and the folders where they were opened."""

import json
import sqlite3
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice

_FIELDS = tuple(item.name for item in fields(LaunchChoice))
CHOICE_COLUMNS = ", ".join(_FIELDS)
CHOICE_PARAMETERS = ", ".join(f":{name}" for name in _FIELDS)
_SAVE = f"REPLACE INTO agent_choice ({CHOICE_COLUMNS}) VALUES ({CHOICE_PARAMETERS})"
_LOAD = f"SELECT {CHOICE_COLUMNS} FROM agent_choice ORDER BY sequence"
_SAVE_DIRECTORY = "REPLACE INTO recent_directory (directory) VALUES (?)"
_LOAD_DIRECTORIES = "SELECT directory FROM recent_directory ORDER BY sequence DESC"
_MAX_RECENT_DIRECTORIES = 5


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
        choices = [choice for row in self._database.execute(_LOAD) if (choice := parse_choice(row))]
        last_agent = choices[-1].agent if choices else None
        return SavedChoices(last_agent, {choice.agent: choice for choice in choices})

    def save(self, choice: LaunchChoice) -> None:
        with self._database:
            self._database.execute(_SAVE, asdict(choice))
            self._database.execute(_SAVE_DIRECTORY, (choice.directory,))

    def load_recent_directories(self) -> list[str]:
        """The newest first, without the ones that no longer exist."""
        directories = (row["directory"] for row in self._database.execute(_LOAD_DIRECTORIES))
        return [folder for folder in directories if Path(folder).is_dir()][:_MAX_RECENT_DIRECTORIES]


def encode_choice(choice: LaunchChoice) -> str:
    return json.dumps(asdict(choice))


def decode_choice(text: str) -> LaunchChoice | None:
    try:
        return parse_choice(json.loads(text))
    except (ValueError, KeyError, TypeError):
        return None


def parse_choice(row: sqlite3.Row | Mapping) -> LaunchChoice | None:
    """A choice that this version does not accept is ignored: the user just chooses again."""
    try:
        typed = {
            "agent": Agent(row["agent"]),
            "origin": Origin(row["origin"]),
            "permission": Permission(row["permission"]),
            "session": Session(row["session"]),
        }
        return LaunchChoice(**{name: row[name] for name in _FIELDS} | typed)
    except ValueError:
        return None
