"""Client of the local Ollama API. Requests run in threads and answer in the main loop."""

import json
import re
import threading
import urllib.request
from collections.abc import Callable
from datetime import datetime
from typing import Any

from gi.repository import GLib

from tropeiro.domain.model import InstalledModel, LoadedModel, ModelDetails

DEFAULT_URL = "http://127.0.0.1:11434"
_READ_TIMEOUT_SECONDS = 5
_WRITE_TIMEOUT_SECONDS = 30

OnAnswer = Callable[[Any, str | None], None]  # (answer, None) or (None, error)


class OllamaApi:
    def __init__(self, url: str = DEFAULT_URL) -> None:
        self.url = url

    def list_installed(self, on_answer: OnAnswer) -> None:
        self._request("GET", "/api/tags", None, parse_installed, on_answer)

    def list_loaded(self, on_answer: OnAnswer) -> None:
        self._request("GET", "/api/ps", None, parse_loaded, on_answer)

    def read_details(self, model: str, on_answer: OnAnswer) -> None:
        self._request("POST", "/api/show", {"model": model}, parse_details, on_answer)

    def unload(self, model: str, on_answer: OnAnswer) -> None:
        body = {"model": model, "keep_alive": 0}
        self._request("POST", "/api/generate", body, bool, on_answer)

    def delete(self, model: str, on_answer: OnAnswer) -> None:
        self._request("DELETE", "/api/delete", {"model": model}, lambda _: True, on_answer)

    def _request(
        self, method: str, path: str, body: dict | None, parse: Callable[[dict], Any], on_answer: OnAnswer
    ) -> None:
        def work() -> None:
            try:
                answer, error = parse(self._send(method, path, body)), None
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as failure:
                answer, error = None, str(failure) or type(failure).__name__
            GLib.idle_add(on_answer, answer, error)

        threading.Thread(target=work, daemon=True).start()

    def _send(self, method: str, path: str, body: dict | None) -> dict:
        request = urllib.request.Request(
            self.url + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method=method,
        )
        timeout = _READ_TIMEOUT_SECONDS if body is None else _WRITE_TIMEOUT_SECONDS
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            return json.loads(answer.read() or b"{}")  # deleting answers without a body


def parse_installed(payload: dict) -> list[InstalledModel]:
    return [
        InstalledModel(
            name=item["name"],
            size_bytes=item.get("size", 0),
            parameter_size=(item.get("details") or {}).get("parameter_size"),
        )
        for item in payload.get("models") or []
    ]


def parse_loaded(payload: dict) -> list[LoadedModel]:
    return [
        LoadedModel(
            name=item["name"],
            size_bytes=item.get("size", 0),
            vram_bytes=item.get("size_vram", 0),
            expires_at=_parse_instant(item.get("expires_at")),
        )
        for item in payload.get("models") or []
    ]


def parse_details(payload: dict) -> ModelDetails:
    context = re.search(r"^num_ctx\s+(\d+)", payload.get("parameters") or "", re.MULTILINE)
    return ModelDetails(
        supports_thinking="thinking" in (payload.get("capabilities") or []),
        thinking_values=tuple((payload.get("thinking") or {}).get("values") or ()),
        context_tokens=int(context[1]) if context else None,
    )


def _parse_instant(text: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(text or "")
    except ValueError:
        return None
