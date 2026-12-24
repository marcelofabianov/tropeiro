"""Ollama API with invented models, on a random port. It is also a proxy that blocks the internet."""

import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from tests.support import agent_answers

THINKER = "mimo-code:latest"
PLAIN = "small:1b"
MARKUP = "x<b>&y"
LOADED_MARKUP = "a<b>&c:7b"
GB = 1_000_000_000


def loaded(name: str, seconds: float, size: int = 7_674_160_741, vram: int | None = None) -> dict:
    expires_at = datetime.now().astimezone() + timedelta(seconds=seconds)
    return {
        "name": name,
        "size": size,
        "size_vram": size if vram is None else vram,
        "expires_at": expires_at.isoformat(),
    }


def default_loaded() -> list[dict]:
    return [loaded(THINKER, 290), loaded(LOADED_MARKUP, 9e9, 4 * GB, GB)]


def default_installed() -> list[dict]:
    return [
        {"name": PLAIN, "size": GB, "details": {}},
        {"name": THINKER, "size": 6_550_811_049, "details": {"parameter_size": "9.0B"}},
        {"name": MARKUP, "size": 9_608_350_718, "details": None},
    ]


def default_details() -> dict[str, dict]:
    return {
        PLAIN: {"capabilities": ["completion"]},
        THINKER: {
            "capabilities": ["thinking"],
            "thinking": {"values": [False, True]},
            "parameters": "num_ctx                        65536\ntemperature 0.6",
        },
        MARKUP: {"capabilities": ["thinking"], "thinking": {"values": ["low", True, "high", "max"]}},
    }


@dataclass
class FakeOllama:
    loaded: list[dict] = field(default_factory=default_loaded)
    installed: list[dict] = field(default_factory=default_installed)
    details: dict[str, dict] = field(default_factory=default_details)
    failing: bool = False
    changes: list[tuple[str, dict]] = field(default_factory=list)
    conversations: list[dict] = field(default_factory=list)
    blocked_hosts: list[str] = field(default_factory=list)
    tool_folders: dict[str, Any] = field(default_factory=dict)  # model: where it tries to act

    def __post_init__(self) -> None:
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_Handler, self))
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


class _Handler(BaseHTTPRequestHandler):
    def __init__(self, ollama: FakeOllama, *args: Any) -> None:
        self.ollama = ollama
        super().__init__(*args)

    def log_message(self, *_: Any) -> None:
        pass

    def _body(self) -> dict:
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def _answer(self, content: bytes, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _stream(self, chunks: list[str]) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write("".join(chunks).encode())

    def do_CONNECT(self) -> None:
        self.ollama.blocked_hosts.append(self.path)
        self.close_connection = True

    def do_HEAD(self) -> None:
        self._answer(b"")

    def do_GET(self) -> None:
        models = self.ollama.installed if self.path == "/api/tags" else self.ollama.loaded
        self._answer(json.dumps({"models": models}).encode())

    def do_POST(self) -> None:
        body = self._body()
        path = self.path.split("?")[0]
        if path in agent_answers.BY_PATH:
            self.ollama.conversations.append(body)
            self._stream(agent_answers.BY_PATH[path](body, self.ollama.tool_folders))
        elif path == "/api/show":
            self._answer(json.dumps(self.ollama.details.get(body["model"], {})).encode())
        elif path == "/api/generate":
            self._change(body, self.ollama.loaded, b'{"done_reason": "unload"}')
        else:
            self._answer(b"{}", 404)

    def do_DELETE(self) -> None:
        self._change(self._body(), self.ollama.installed, b"")

    def _change(self, body: dict, models: list[dict], answer: bytes) -> None:
        self.ollama.changes.append((self.path, body))
        if self.ollama.failing:
            self._answer(b"{}", 500)
            return
        models[:] = [model for model in models if model["name"] != body["model"]]
        self._answer(answer)
