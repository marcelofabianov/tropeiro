"""Reads the public pages of the Ollama library, which has no API to list what can be installed."""

import re
import urllib.request
from collections.abc import Callable
from html.parser import HTMLParser

from tropeiro.domain.catalog import CatalogModel, ModelVariant
from tropeiro.infrastructure.background import OnAnswer, answer_later

SITE_URL = "https://ollama.com"
_LIBRARY = "/library/"
_TIMEOUT_SECONDS = 20
_USER_AGENT = "tropeiro"
_UNITS = {"": 1, "K": 10**3, "M": 10**6, "G": 10**9, "B": 10**9, "T": 10**12}
_PARAMETER_SIZE = re.compile(r"e?\d[\d.]*(x\d[\d.]*)?[bmt]", re.IGNORECASE)
_CLOUD_TAG = re.compile(r'href="/library/[^":]+:[^"]*cloud"')
_VARIANT_LINK = re.compile(r'href="/library/[^":]+:(?![^"]*cloud")')
_VARIANT = re.compile(
    r"• (?P<size>[\d.]+) ?(?P<unit>[KMGT])B • (?:(?P<context>[\d.]+[KM]?) context window)?"
    r"[ •]*(?:(?P<inputs>[\w, ]+?) input)?"
)


class LibraryChangedError(ValueError):
    """The page does not have the expected content."""


class LibrarySite:
    def __init__(self, url: str = SITE_URL) -> None:
        self.url = url

    def list_models(self, on_answer: OnAnswer) -> None:
        answer_later(lambda: parse_models(self._read(_LIBRARY.rstrip("/"))), on_answer)

    def list_variants(self, model: str, on_answer: OnAnswer) -> None:
        answer_later(lambda: parse_variants(self._read(f"{_LIBRARY}{model}/tags")), on_answer)

    def _read(self, path: str) -> str:
        request = urllib.request.Request(self.url + path, headers={"User-Agent": _USER_AGENT})
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS) as answer:
            return answer.read().decode()


class _LibraryLinks(HTMLParser):
    """Collects the texts inside each link to the library. Classes are ignored: they change a lot."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, list[str]]] = []
        self._inside = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        target = dict(attrs).get("href") or ""
        if tag == "a" and target.startswith(_LIBRARY):
            self._inside = True
            self.links.append((target.removeprefix(_LIBRARY), []))

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._inside = False

    def handle_data(self, data: str) -> None:
        text = " ".join(data.split())
        if self._inside and text:
            self.links[-1][1].append(text)


def parse_models(page: str) -> list[CatalogModel]:
    return _parse_links(page, _parse_model)


def parse_variants(page: str) -> list[ModelVariant]:
    """The ones that run in the cloud are left out, so the list may be empty."""
    if _CLOUD_TAG.search(page) and not _VARIANT_LINK.search(page):
        return []
    return _parse_links(page, _parse_variant)


def _parse_links[T](page: str, parse: Callable[[str, list[str]], T | None]) -> list[T]:
    parser = _LibraryLinks()
    parser.feed(page)
    found = {name: item for name, texts in parser.links if (item := parse(name, texts))}
    if not found:
        raise LibraryChangedError("a página da biblioteca mudou de formato")
    return list(found.values())


def _parse_model(name: str, texts: list[str]) -> CatalogModel | None:
    if "Pulls" not in texts:
        return None
    pulls = texts.index("Pulls") - 1
    badges = [text for text in texts[1:pulls] if " " not in text]
    description = next((text for text in texts[1:pulls] if " " in text), "")
    sizes = tuple(text for text in badges if _PARAMETER_SIZE.fullmatch(text))
    return CatalogModel(
        name=name,
        description=description,
        parameter_sizes=sizes,
        capabilities=tuple(text for text in badges if text not in sizes),
        downloads=_parse_count(texts[pulls]),
    )


def _parse_variant(name: str, texts: list[str]) -> ModelVariant | None:
    found = _VARIANT.search(" ".join(texts))
    if not found or name.endswith("cloud"):
        return None
    return ModelVariant(
        name=name,
        size_bytes=round(float(found["size"]) * _UNITS[found["unit"]]),
        context=found["context"] or "",
        inputs=found["inputs"] or "",
    )


def _parse_count(text: str) -> int:
    number = text.replace(",", "")
    unit = number[-1] if number[-1].isalpha() else ""
    return round(float(number.removesuffix(unit)) * _UNITS[unit])
