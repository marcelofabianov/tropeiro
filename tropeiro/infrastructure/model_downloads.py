"""Installs models through the local Ollama. The downloads outlive the window that started them."""

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterable

from gi.repository import GLib, GObject

from tropeiro.domain.catalog import DownloadProgress


class DownloadError(ValueError):
    """Ollama refused or interrupted the download."""


class ProgressReader:
    """Adds up the files of a model, which Ollama reports one by one."""

    def __init__(self) -> None:
        self._files: dict[str, tuple[int, int]] = {}

    def read(self, event: dict) -> DownloadProgress:
        if event.get("error"):
            raise DownloadError(event["error"])
        if "digest" in event:
            self._files[event["digest"]] = (event.get("completed", 0), event.get("total", 0))
        completed = sum(done for done, _ in self._files.values())
        total = sum(size for _, size in self._files.values())
        return DownloadProgress(completed, total, bool(self._files) and "digest" not in event)


class ModelDownloads(GObject.Object):
    @GObject.Signal
    def changed(self) -> None:
        """A download started, advanced or ended."""

    @GObject.Signal
    def finished(self, model: str, error: str) -> None:
        """The error is empty on success. A canceled download does not get here."""

    def __init__(self, api_url: str) -> None:
        super().__init__()
        self._api_url = api_url
        self._canceled: dict[str, threading.Event] = {}
        self.active: dict[str, DownloadProgress] = {}

    def start(self, model: str) -> None:
        if model in self.active:
            return
        canceled = self._canceled[model] = threading.Event()
        self.active[model] = DownloadProgress()
        self.emit("changed")
        threading.Thread(target=self._run, args=(model, canceled), daemon=True).start()

    def cancel(self, model: str) -> None:
        """Closes the connection at the next report. Ollama resumes it if it is started again."""
        if model in self._canceled:
            self._canceled[model].set()
            self.emit("changed")

    def is_canceling(self, model: str) -> bool:
        return model in self._canceled and self._canceled[model].is_set()

    def _run(self, model: str, canceled: threading.Event) -> None:
        error = ""
        try:
            self._download(model, canceled)
        except (OSError, ValueError) as failure:
            error = str(failure) or type(failure).__name__
        GLib.idle_add(self._finish, model, error)

    def _download(self, model: str, canceled: threading.Event) -> None:
        request = urllib.request.Request(
            f"{self._api_url}/api/pull", data=json.dumps({"model": model}).encode(), method="POST"
        )
        try:
            # Without a timeout: Ollama says nothing while it checks a large file.
            with urllib.request.urlopen(request) as events:
                self._follow(model, events, canceled)
        except urllib.error.HTTPError as failure:
            raise DownloadError(_read_error(failure)) from failure

    def _follow(self, model: str, events: Iterable[bytes], canceled: threading.Event) -> None:
        reader, status = ProgressReader(), None
        for line in events:
            if canceled.is_set():
                return
            event = json.loads(line)
            status = event.get("status")
            GLib.idle_add(self._advance, model, reader.read(event))
        if status != "success":
            raise DownloadError("o Ollama interrompeu o download")

    def _advance(self, model: str, progress: DownloadProgress) -> None:
        self.active[model] = progress
        self.emit("changed")

    def _finish(self, model: str, error: str) -> None:
        canceled = self.is_canceling(model)
        del self.active[model], self._canceled[model]
        self.emit("changed")
        if not canceled:
            self.emit("finished", model, error)


def _read_error(failure: urllib.error.HTTPError) -> str:
    try:
        return json.loads(failure.read())["error"]
    except (ValueError, KeyError, TypeError):
        return str(failure)
