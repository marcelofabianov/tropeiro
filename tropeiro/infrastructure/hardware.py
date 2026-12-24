"""Reads how much memory this computer has."""

import re
from pathlib import Path

from tropeiro.domain.fitness import Hardware
from tropeiro.infrastructure.gpu import Gpu

MEMORY_FILE = Path("/proc/meminfo")
_BYTES_PER_KIB = 1024


def read_hardware(gpu: Gpu, memory_file: Path = MEMORY_FILE) -> Hardware | None:
    """None when the system does not tell the memory, so that no model gets a wrong grade."""
    try:
        found = re.search(r"^MemTotal:\s+(\d+) kB", memory_file.read_text(), re.MULTILINE)
    except OSError:
        return None
    if not found:
        return None
    return Hardware(int(found[1]) * _BYTES_PER_KIB, gpu.read().total_bytes or 0)
