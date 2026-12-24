"""Values as the user reads them."""

from datetime import datetime, timedelta

from tropeiro.domain.model import InstalledModel, LoadedModel

_BYTES_PER_GB = 1e9
_FULLY_ON_GPU = 100
_MINUTE = timedelta(minutes=1)
_HOUR = timedelta(hours=1)
_NEVER = timedelta(days=365)  # a negative keep_alive becomes a date centuries away


def format_size(size_bytes: int) -> str:
    return f"{size_bytes / _BYTES_PER_GB:.1f} GB".replace(".", ",")


def describe_installed(model: InstalledModel) -> str:
    text = f"{format_size(model.size_bytes)} em disco"
    return f"{text} · {model.parameter_size} de parâmetros" if model.parameter_size else text


def describe_loaded(model: LoadedModel, now: datetime) -> str:
    return f"{_describe_place(model)} · {_describe_time_left(model.time_left(now))}"


def _describe_place(model: LoadedModel) -> str:
    size = format_size(model.size_bytes)
    if model.gpu_percent == _FULLY_ON_GPU:
        return f"{size} na GPU"
    if model.vram_bytes:
        return f"{size}, {model.gpu_percent}% na GPU"
    return f"{size} na RAM"


def _describe_time_left(left: timedelta | None) -> str:
    if left is None:
        return "prazo desconhecido"
    if left <= timedelta(0):
        return "sendo liberado"
    if left > _NEVER:
        return "sem prazo para sair"
    if left < _MINUTE:
        return "sai em menos de 1 min"
    if left < _HOUR:
        return f"sai em {left // _MINUTE} min"
    return f"sai em {left // _HOUR} h"
