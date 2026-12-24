"""Table of the library, versions and downloads."""

import pytest

from tests.support.fake_ollama import THINKER
from tests.support.gtk import find_window, wait_until
from tropeiro.domain.fitness import Hardware
from tropeiro.infrastructure.library_site import LibrarySite
from tropeiro.ui.library_window import LibraryWindow
from tropeiro.ui.variants_window import VariantsWindow

pytestmark = pytest.mark.integration

NAMES = ["tiny", "mimo-code", "sky"]
TINY = {"tiny:latest", "tiny:1b"}


def names(library):
    return [row.value.name for row in library.rows]


@pytest.fixture
def open_library(window, backend):
    backend.hardware = Hardware(ram_bytes=32_000_000_000, vram_bytes=12_000_000_000)
    opened = []

    def open_window():
        window.library_row.emit("activated")
        opened.append(find_window(LibraryWindow))
        return opened[-1]

    yield open_window
    for library in opened:
        library.close()


@pytest.fixture
def library(open_library):
    library = open_library()
    assert wait_until(lambda: names(library) == NAMES and library.installed)
    return library


@pytest.fixture
def variants(library):
    library.open_variants(NAMES.index("tiny"))
    window = find_window(VariantsWindow)
    assert wait_until(lambda: window.buttons.keys() == TINY and window.installed)
    yield window
    window.close()


def install(variants, name="tiny:1b"):
    variants.buttons[name].emit("clicked")
    return variants._downloads


def test_search_and_installed(library):
    assert library.installed >= {THINKER.split(":")[0]}
    assert "3 de 3" in library.status.get_text()
    library.search.set_text("code")
    assert wait_until(lambda: names(library) == ["mimo-code"])
    library.search.set_text("ferramentas")
    assert wait_until(lambda: names(library) == ["tiny"])
    library.search.set_text("nothing like this")
    assert wait_until(lambda: "Nenhum modelo" in library.status.get_text())


def test_sorts_by_downloads(library):
    column = library.table.get_columns().get_item(4)
    library.table.sort_by_column(column, 1)
    assert names(library) == ["mimo-code", "sky", "tiny"]


def test_sorts_by_grade(library):
    assert [library._describe_grade(row.value) for row in library.items] == ["5 · até 1b", "4 · e4b", "—"]
    library.table.sort_by_column(library.table.get_columns().get_item(2), 1)
    assert names(library) == NAMES


def test_without_memory_information_there_is_no_grade(open_library, backend):
    backend.hardware = None
    library = open_library()
    assert wait_until(lambda: names(library) == NAMES)
    assert {library._describe_grade(row.value) for row in library.items} == {"—"}
    library.open_variants(NAMES.index("tiny"))
    window = find_window(VariantsWindow)
    assert "Nota" not in [column.get_title() for column in window.table.get_columns()]
    window.close()


def test_favorites_are_remembered(library, open_library, backend):
    button = library.refresh_button.__class__()
    library.toggle_favorite("sky", button)
    assert button.get_icon_name() == "starred-symbolic"
    library.favorites_button.set_active(True)
    assert names(library) == ["sky"]
    library.close()
    backend.site.url = "http://127.0.0.1:9"  # the saved copy is enough
    again = open_library()
    assert names(again) == ["sky"]
    again.toggle_favorite("sky", button)
    assert names(again) == []


def test_installs_with_progress(window, library, variants, ollama):
    downloads = install(variants)
    assert variants.buttons["tiny:1b"].get_label() == "Instalando…"
    row = window.downloads_group.rows["tiny:1b"]
    assert wait_until(lambda: row.get_subtitle() == "1,0 GB de 4,0 GB · 25%")
    assert row.bar.get_fraction() == pytest.approx(0.25)
    ollama.pull_gate.set()
    assert wait_until(lambda: variants.buttons["tiny:1b"].get_label() == "Instalado")
    assert not variants.buttons["tiny:1b"].get_sensitive()
    assert variants.buttons["tiny:latest"].get_sensitive()
    assert wait_until(lambda: "tiny" in library.installed)
    assert not downloads.active
    assert not window.downloads_group.get_visible()
    assert ollama.changes == [("/api/pull", {"model": "tiny:1b"})]


def test_download_outlives_the_windows_and_can_be_canceled(window, library, variants):
    downloads = install(variants)
    variants.close()
    library.close()
    results = []
    downloads.connect("finished", lambda _downloads, *result: results.append(result))
    row = window.downloads_group.rows["tiny:1b"]
    assert wait_until(lambda: row.bar.get_fraction() > 0)
    row.cancel_button.emit("clicked")
    assert row.get_subtitle() == "Cancelando…"
    assert wait_until(lambda: not downloads.active)
    assert not results


@pytest.mark.parametrize("when", ["refused", "halfway"])
def test_error_frees_the_button(variants, ollama, when):
    ollama.failing = when == "refused"
    ollama.pull_error = "no space left"
    ollama.pull_gate.set()
    results = []
    variants._downloads.connect("finished", lambda _downloads, *result: results.append(result))
    install(variants)
    assert wait_until(lambda: results == [("tiny:1b", "no space left")])
    assert wait_until(variants.buttons["tiny:1b"].get_sensitive)


def test_closing_or_stopping_during_a_download_asks_first(window, variants):
    install(variants)
    window.close()
    assert wait_until(lambda: window.get_visible_dialog() is not None)
    assert "de onde parou" in window.get_visible_dialog().get_body()


def test_cloud_only_model_cannot_be_installed(library):
    library.open_variants(NAMES.index("sky"))
    window = find_window(VariantsWindow)
    assert wait_until(lambda: "só roda na nuvem" in window.status.get_text())
    window.close()


def test_without_ollama_nothing_can_be_installed(library, ollama):
    library._api.url = "http://127.0.0.1:9"
    library.open_variants(NAMES.index("tiny"))
    window = find_window(VariantsWindow)
    assert wait_until(lambda: "não respondeu" in window.status.get_text() and window.buttons.keys() == TINY)
    assert not any(button.get_sensitive() for button in window.buttons.values())
    window.close()


def test_without_internet_it_says_so(window, open_library, backend):
    backend.site = LibrarySite("http://127.0.0.1:9")
    library = open_library()
    assert wait_until(lambda: library.refresh_button.get_sensitive() and library.installed)
    library.installed = set()
    library._read_installed()  # Ollama answers after the site failed
    assert wait_until(lambda: library.installed)
    assert "Não foi possível ler a lista" in library.status.get_text()
