"""Library, favorites and downloads, without the network."""

import pytest

from tests.support import library_pages
from tropeiro.domain.catalog import CatalogModel, DownloadProgress, ModelVariant
from tropeiro.infrastructure.library_site import LibraryChangedError, parse_models, parse_variants
from tropeiro.infrastructure.model_downloads import DownloadError, ProgressReader
from tropeiro.ui.formatting import describe_download, format_count
from tropeiro.ui.labels import describe_capabilities, translate_inputs

pytestmark = pytest.mark.unit


def test_reads_the_library():
    tiny, code, sky = parse_models(library_pages.LIBRARY)
    assert tiny == CatalogModel("tiny", "A small model & fast.", ("1b", "8x7b"), ("tools",), 1234)
    assert (code.parameter_sizes, code.downloads) == (("e4b",), 122_100_000)
    assert sky.capabilities == ("vision", "cloud")


def test_reads_the_variants_without_the_cloud():
    assert parse_variants(library_pages.TINY) == [
        ModelVariant("tiny:latest", 5_200_000_000, "40K", "Text, Image"),
        ModelVariant("tiny:1b", 523_000_000, "", "Text, Image"),
    ]
    assert parse_variants(library_pages.SKY) == []


@pytest.mark.parametrize("parse", [parse_models, parse_variants])
def test_a_new_format_is_an_error_and_not_an_empty_list(parse):
    with pytest.raises(LibraryChangedError):
        parse('<html><a href="/library/tiny:1b">tiny</a></html>')


@pytest.mark.parametrize(
    ("search", "found"), [("", True), ("TINY fast", True), ("tools", True), ("tiny slow", False)]
)
def test_search(search, found):
    assert CatalogModel("tiny", "Small and fast", (), ("tools",)).matches(search) is found


@pytest.mark.parametrize(
    ("search", "found"),
    [("raciocínio", True), ("RACIOCINIO tiny", True), ("thinking", True), ("imagens", False)],
)
def test_search_by_the_name_on_the_screen_with_or_without_accents(search, found):
    model = CatalogModel("tiny", "Small", (), ("thinking",))
    assert model.matches(search, describe_capabilities(model.capabilities)) is found


def test_progress_adds_up_the_files():
    reader = ProgressReader()
    assert reader.read({"status": "pulling manifest"}) == DownloadProgress()
    reader.read({"digest": "a", "total": 300, "completed": 100})
    assert reader.read({"digest": "b", "total": 100}) == DownloadProgress(100, 400)
    assert reader.read({"status": "verifying sha256 digest"}).finishing
    with pytest.raises(DownloadError, match="no space"):
        reader.read({"error": "no space"})


@pytest.mark.parametrize(
    ("progress", "text"),
    [
        (DownloadProgress(), "Preparando…"),
        (DownloadProgress(1_000_000_000, 4_000_000_000), "1,0 GB de 4,0 GB · 25%"),
        (DownloadProgress(4, 4, finishing=True), "Conferindo os arquivos…"),
    ],
)
def test_download_text(progress, text):
    assert describe_download(progress) == text


def test_small_texts():
    counts = [format_count(count) for count in (999, 13_600, 5_000, 122_100_000)]
    assert counts == ["999", "13,6 mil", "5 mil", "122,1 mi"]
    assert translate_inputs("Text, Image") == "Texto, Imagem"
    assert translate_inputs("") == ""
