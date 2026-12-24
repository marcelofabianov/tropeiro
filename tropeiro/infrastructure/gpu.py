"""Reads the GPU usage that the amdgpu driver publishes in sysfs."""

from dataclasses import dataclass
from pathlib import Path

SYSFS_CARDS = Path("/sys/class/drm")


@dataclass(frozen=True)
class GpuUsage:
    load_percent: int | None = None
    used_bytes: int | None = None
    total_bytes: int | None = None


class Gpu:
    def __init__(self, cards: Path = SYSFS_CARDS) -> None:
        self.device = _find_device(cards)

    def read(self) -> GpuUsage:
        if not self.device:
            return GpuUsage()
        return GpuUsage(
            load_percent=_read_number(self.device / "gpu_busy_percent"),
            used_bytes=_read_number(self.device / "mem_info_vram_used"),
            total_bytes=_read_number(self.device / "mem_info_vram_total"),
        )


def _find_device(cards: Path) -> Path | None:
    """The card with the most memory, so an integrated GPU does not win."""
    devices = [file.parent for file in cards.glob("card*/device/mem_info_vram_total")]
    return max(devices, key=lambda device: _read_number(device / "mem_info_vram_total") or 0, default=None)


def _read_number(file: Path) -> int | None:
    try:
        return int(file.read_text())
    except (OSError, ValueError):
        return None
