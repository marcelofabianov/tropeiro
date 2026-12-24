"""Models that the Ollama library offers and their downloads."""

import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogModel:
    name: str
    description: str = ""
    parameter_sizes: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    downloads: int = 0

    def matches(self, search: str, screen_text: str = "") -> bool:
        """screen_text: what the user sees about the model in their language."""
        text = _simplify(" ".join((self.name, self.description, *self.capabilities, screen_text)))
        return all(word in text for word in _simplify(search).split())


@dataclass(frozen=True)
class ModelVariant:
    name: str  # with the tag, as Ollama installs it
    size_bytes: int
    context: str = ""
    inputs: str = ""


@dataclass(frozen=True)
class DownloadProgress:
    completed_bytes: int = 0
    total_bytes: int = 0
    finishing: bool = False  # everything arrived and Ollama is checking it

    @property
    def fraction(self) -> float:
        return min(self.completed_bytes / self.total_bytes, 1) if self.total_bytes else 0


def _simplify(text: str) -> str:
    """Without accents and capital letters."""
    letters = unicodedata.normalize("NFKD", text)
    return "".join(letter for letter in letters if not unicodedata.combining(letter)).casefold()
