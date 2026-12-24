"""Models that the Ollama library offers and their downloads."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogModel:
    name: str
    description: str = ""
    parameter_sizes: tuple[str, ...] = ()
    capabilities: tuple[str, ...] = ()
    downloads: int = 0

    def matches(self, search: str) -> bool:
        text = " ".join((self.name, self.description, *self.capabilities)).casefold()
        return all(word in text for word in search.casefold().split())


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
