"""Controls the Ollama service through systemctl. The system asks for the password."""

from collections.abc import Callable, Sequence

from tropeiro.domain.service import ServiceState, ServiceStatus
from tropeiro.infrastructure.process import OnResult, run

OLLAMA_UNIT = "ollama.service"
_BOOT = {"enabled": True, "disabled": False}


class SystemdService:
    def __init__(self, unit: str = OLLAMA_UNIT, systemctl: Sequence[str] = ("systemctl",)) -> None:
        self.unit = unit
        self.systemctl = tuple(systemctl)

    def read_status(self, on_status: Callable[[ServiceStatus], None]) -> None:
        command = [*self.systemctl, "show", "--property=ActiveState,UnitFileState", self.unit]
        run(command, lambda result: on_status(parse_status(result.output)))

    def start(self, on_result: OnResult) -> None:
        self._act("start", on_result)

    def stop(self, on_result: OnResult) -> None:
        self._act("stop", on_result)

    def restart(self, on_result: OnResult) -> None:
        self._act("restart", on_result)

    def set_start_on_boot(self, enabled: bool, on_result: OnResult) -> None:
        self._act("enable" if enabled else "disable", on_result)

    def _act(self, action: str, on_result: OnResult) -> None:
        run([*self.systemctl, action, self.unit], on_result)


def parse_status(output: str) -> ServiceStatus:
    fields = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
    state = ServiceState.parse(fields.get("ActiveState", ""))
    return ServiceStatus(state, _BOOT.get(fields.get("UnitFileState", "")))
