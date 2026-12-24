"""Models that Ollama has on disk and in memory."""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class InstalledModel:
    name: str
    size_bytes: int
    parameter_size: str | None = None


@dataclass(frozen=True)
class LoadedModel:
    name: str
    size_bytes: int
    vram_bytes: int
    expires_at: datetime | None

    @property
    def gpu_percent(self) -> int:
        if self.size_bytes <= 0:
            return 0
        return min(self.vram_bytes * 100 // self.size_bytes, 100)

    def time_left(self, now: datetime) -> timedelta | None:
        return self.expires_at - now if self.expires_at else None


@dataclass(frozen=True)
class ModelDetails:
    supports_thinking: bool = False
    thinking_values: tuple[bool | str, ...] = ()
    context_tokens: int | None = None  # None: the model leaves it to Ollama
