"""Temporary service of the user, so the tests never touch the real Ollama."""

import os
import subprocess
from pathlib import Path

SYSTEMCTL = ("systemctl", "--user")
_UNIT = """[Service]
ExecStart=/bin/sh -c "echo test line; exec sleep 300"
[Install]
WantedBy=default.target
"""


class UserUnit:
    def __init__(self) -> None:
        self.name = f"tropeiro-test-{os.getpid()}.service"
        self.file = Path(os.environ["XDG_RUNTIME_DIR"]) / "systemd/user" / self.name
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(_UNIT)
        self.systemctl("daemon-reload")

    def systemctl(self, *arguments: str) -> str:
        result = subprocess.run([*SYSTEMCTL, *arguments], capture_output=True, text=True, check=False)
        return result.stdout.strip()

    @property
    def active(self) -> bool:
        return self.systemctl("is-active", self.name) == "active"

    @property
    def enabled(self) -> bool:
        return self.systemctl("is-enabled", self.name) == "enabled"

    @property
    def pid(self) -> str:
        return self.systemctl("show", "-P", "MainPID", self.name)

    def reset(self) -> None:
        # "disable" reloads the whole systemd of the user, so it only runs when needed.
        if (self.file.parent / "default.target.wants" / self.name).is_symlink():
            self.systemctl("disable", "--quiet", self.name)
        self.systemctl("stop", self.name)

    def remove(self) -> None:
        self.reset()
        self.file.unlink(missing_ok=True)
        self.systemctl("daemon-reload")
