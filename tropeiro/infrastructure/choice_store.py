"""Keeps the last choice made for each agent."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from gi.repository import GLib

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice


@dataclass
class SavedChoices:
    last_agent: Agent | None = None
    by_agent: dict[Agent, LaunchChoice] = field(default_factory=dict)

    @property
    def last(self) -> LaunchChoice | None:
        return self.by_agent.get(self.last_agent)


class ChoiceStore:
    def __init__(self, file: Path | None = None) -> None:
        self.file = file or Path(GLib.get_user_config_dir()) / "tropeiro" / "agent.json"

    def load(self) -> SavedChoices:
        """An unreadable file or choice is ignored: the user just chooses again."""
        try:
            content = json.loads(self.file.read_text())
            choices = [_parse_choice(item) for item in content["choices"]]
            last = Agent(content["last_agent"])
        except (OSError, ValueError, KeyError, TypeError):
            return SavedChoices()
        return SavedChoices(last, {choice.agent: choice for choice in choices})

    def save(self, choice: LaunchChoice) -> None:
        choices = self.load().by_agent | {choice.agent: choice}
        content = {"last_agent": choice.agent, "choices": [asdict(item) for item in choices.values()]}
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n")


def _parse_choice(item: dict) -> LaunchChoice:
    typed = {
        "agent": Agent(item["agent"]),
        "origin": Origin(item["origin"]),
        "permission": Permission(item["permission"]),
        "session": Session(item["session"]),
    }
    return LaunchChoice(**{**item, **typed})
