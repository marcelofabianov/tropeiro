"""A launch choice saved with a name."""

from dataclasses import dataclass

from tropeiro.domain.launch import LaunchChoice

MAX_NAME_LENGTH = 40


@dataclass(frozen=True)
class Profile:
    id: int
    name: str
    choice: LaunchChoice


def clean_name(name: str) -> str:
    """One line and nothing invisible: the name also goes to a file of the GNOME menu."""
    line = " ".join(name.split())
    return "".join(letter for letter in line if letter.isprintable())[:MAX_NAME_LENGTH].strip()


def is_same_name(one: str, other: str) -> bool:
    return clean_name(one).casefold() == clean_name(other).casefold()
