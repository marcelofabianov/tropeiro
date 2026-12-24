"""State of the Ollama service."""

from dataclasses import dataclass
from enum import StrEnum


class ServiceState(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    FAILED = "failed"
    ACTIVATING = "activating"
    DEACTIVATING = "deactivating"
    RESTARTING = "restarting"  # ours: systemd reports a restart as other states
    UNKNOWN = "unknown"

    @classmethod
    def parse(cls, value: str) -> "ServiceState":
        return cls(value) if value in cls else cls.UNKNOWN

    @property
    def can_stop(self) -> bool:
        # A service that restarts in a loop stays in "activating" and must be stoppable.
        return self in (ServiceState.ACTIVE, ServiceState.ACTIVATING)

    @property
    def can_start(self) -> bool:
        return self in (ServiceState.INACTIVE, ServiceState.FAILED)


@dataclass(frozen=True)
class ServiceStatus:
    state: ServiceState
    starts_on_boot: bool | None  # None: systemd does not let it change
