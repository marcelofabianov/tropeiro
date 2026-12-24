"""Reasoning efforts that each model accepts. None means the default of the model."""

from dataclasses import dataclass

from tropeiro.domain.agent import Agent
from tropeiro.domain.model import ModelDetails

OFF = "none"
ON = "on"  # for models that only switch reasoning on and off
CLAUDE_EFFORTS = ("low", "medium", "high", "xhigh", "max")
CODEX_DEFAULT_EFFORTS = ("low", "medium", "high")
_VALUES_BEFORE_METADATA = (False, "low", "medium", "high")

Efforts = tuple[str | None, ...]


@dataclass(frozen=True)
class AccountModel:
    id: str | None  # None: the default of the account
    name: str | None
    efforts: Efforts


CLAUDE_ACCOUNT_MODELS = tuple(
    AccountModel(id=alias, name=alias.capitalize() if alias else None, efforts=(None, *CLAUDE_EFFORTS))
    for alias in (None, "fable", "opus", "sonnet", "haiku")
)


def ollama_efforts(details: ModelDetails, agent: Agent) -> Efforts:
    if not details.supports_thinking:
        return (None,)
    values = details.thinking_values or _VALUES_BEFORE_METADATA
    named = tuple(value for value in values if isinstance(value, str))
    if agent is Agent.CLAUDE:
        named = tuple(value for value in named if value in CLAUDE_EFFORTS)
    if not named and True in values:
        named = (ON,)
    off = (OFF,) if False in values else ()
    return (None, *off, *named)
