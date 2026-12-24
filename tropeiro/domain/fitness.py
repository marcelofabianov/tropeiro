"""How well a model fits this computer, from 0 to 5. It looks at memory, not at speed."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum

_MEMORY_PER_FILE_BYTE = 1.2  # the model in use also needs room for the conversation
_FILE_BYTES_PER_PARAMETER = 0.65  # average of the default versions in the library
_USABLE_VRAM = 0.9  # the desktop uses the rest
_USABLE_RAM = 0.8
_SPARE_VRAM = 0.6  # up to here there is room for a long conversation
_MOSTLY_ON_GPU = 0.6
_NEAR_THE_LIMIT = 0.85
_EFFECTIVE_FACTOR = 3  # "e4b" names what it uses at a time, and the file is about 3 times that
_UNITS = {"m": 10**6, "b": 10**9, "t": 10**12}
_PARAMETERS = re.compile(r"(?P<effective>e?)(?:(?P<experts>\d+)x)?(?P<number>\d+(?:\.\d+)?)(?P<unit>[mbt])")


class Fitness(IntEnum):
    DOES_NOT_RUN = 0
    AT_THE_LIMIT = 1
    SLOW = 2
    REASONABLE = 3
    GOOD = 4
    COMFORTABLE = 5


@dataclass(frozen=True)
class Hardware:
    ram_bytes: int
    vram_bytes: int = 0


@dataclass(frozen=True)
class BestFit:
    fitness: Fitness
    parameter_size: str  # the largest one with this grade


def rate_file(size_bytes: float, hardware: Hardware) -> Fitness:
    needed = size_bytes * _MEMORY_PER_FILE_BYTE
    vram = hardware.vram_bytes * _USABLE_VRAM
    total = vram + hardware.ram_bytes * _USABLE_RAM
    grades = (  # the first one that applies
        (needed > total, Fitness.DOES_NOT_RUN),
        (needed <= vram * _SPARE_VRAM, Fitness.COMFORTABLE),
        (needed <= vram, Fitness.GOOD),
        (needed > total * _NEAR_THE_LIMIT, Fitness.AT_THE_LIMIT),
        (vram >= needed * _MOSTLY_ON_GPU, Fitness.REASONABLE),
    )
    return next((fitness for applies, fitness in grades if applies), Fitness.SLOW)


def find_best_fit(parameter_sizes: Iterable[str], hardware: Hardware) -> BestFit | None:
    """The best grade among the sizes of a model, estimated: the library does not tell the files."""
    files = {size: file for size in parameter_sizes if (file := estimate_file(size))}
    if not files:
        return None
    return max(
        (BestFit(rate_file(file, hardware), size) for size, file in files.items()),
        key=lambda fit: (fit.fitness, files[fit.parameter_size]),
    )


def estimate_file(parameter_size: str) -> float | None:
    found = _PARAMETERS.fullmatch(parameter_size.lower())
    if not found:
        return None
    parameters = float(found["number"]) * _UNITS[found["unit"]] * int(found["experts"] or 1)
    return parameters * _FILE_BYTES_PER_PARAMETER * (_EFFECTIVE_FACTOR if found["effective"] else 1)
