"""Runs the installed agents with isolated settings and without the internet."""

import fcntl
import os
import pty
import select
import shutil
import signal
import struct
import termios
import time
from collections.abc import Callable
from pathlib import Path

from tests.support.fake_ollama import FakeOllama
from tropeiro.domain.launch import LaunchPlan

_HIDDEN = ("OPENCODE", "HERDR", "ORCA", "CLAUDE", "ANTHROPIC", "CODEX", "OPENAI")
_LOCAL = "127.0.0.1,localhost"
_SCREEN = struct.pack("HHHH", 40, 120, 0, 0)
_FIRST_ENTER_SECONDS = 5
_NEXT_ENTER_SECONDS = 3
_READ_BYTES = 65536


def isolated_env(plan: LaunchPlan, ollama: FakeOllama, home: Path) -> dict[str, str]:
    env = {name: value for name, value in os.environ.items() if not name.startswith(_HIDDEN)}
    env |= dict.fromkeys(("HTTPS_PROXY", "https_proxy"), ollama.url)
    env |= dict.fromkeys(("NO_PROXY", "no_proxy"), _LOCAL)
    env |= {"CLAUDE_CONFIG_DIR": str(home), "CODEX_HOME": str(home), "TERM": "xterm-256color"}
    for name in ("config", "data", "state", "cache"):
        folder = home / name
        folder.mkdir(parents=True, exist_ok=True)
        env[f"XDG_{name.upper()}_HOME"] = str(folder)
    return env | plan.set_env


def copy_opencode_settings(home: Path) -> None:
    """The settings of the user are part of what must not change the chosen model."""
    settings = Path.home() / ".config/opencode/opencode.json"
    if settings.exists():
        (home / "config/opencode").mkdir(parents=True, exist_ok=True)
        shutil.copy(settings, home / "config/opencode")


class Screen:
    """A program in its own terminal."""

    def __init__(self, command: list[str], env: dict[str, str], folder: Path) -> None:
        self.output = b""
        self._pid, self._terminal = pty.fork()
        if self._pid == 0:
            os.chdir(folder)
            os.execvpe(command[0], command, env)
        fcntl.ioctl(self._terminal, termios.TIOCSWINSZ, _SCREEN)

    def read(self) -> None:
        while select.select([self._terminal], [], [], 0)[0]:
            try:
                self.output += os.read(self._terminal, _READ_BYTES)
            except OSError:
                return

    def press_enter(self) -> None:
        os.write(self._terminal, b"\r")

    def close(self) -> None:
        for action in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.kill(self._pid, action)
            except ProcessLookupError:
                break
            time.sleep(0.3)
        os.waitpid(self._pid, 0)
        os.close(self._terminal)


def follow(
    screens: dict[str, Screen], done: Callable[[], bool], asked: Callable[[], set[str]], timeout: float
) -> None:
    """Reads the screens until they are done. The keys are the models that each one must call."""
    start = time.monotonic()
    next_enter = start + _FIRST_ENTER_SECONDS
    while time.monotonic() - start < timeout and not done():
        for screen in screens.values():
            screen.read()
        if time.monotonic() > next_enter:
            # Sometimes the question is only typed and needs Enter. Whoever has already sent it
            # must not receive one, because it would approve a permission request.
            next_enter = time.monotonic() + _NEXT_ENTER_SECONDS
            for model in screens.keys() - asked():
                screens[model].press_enter()
        time.sleep(0.05)
