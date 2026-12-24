"""Warns when ollama.com changes the pages that the table depends on. Nothing is installed."""

import urllib.error

import pytest

from tropeiro.infrastructure.library_site import LibrarySite, parse_models, parse_variants

pytestmark = pytest.mark.e2e

EXPECTED_MODELS = 100


def read(path):
    try:
        return LibrarySite()._read(path)
    except urllib.error.URLError as error:
        pytest.skip(f"ollama.com is out of reach: {error}")


def test_library_page():
    models = parse_models(read("/library"))
    assert len(models) > EXPECTED_MODELS
    assert all(model.description and model.downloads for model in models)
    assert any(model.parameter_sizes and model.capabilities for model in models)


def test_variants_page():
    variants = parse_variants(read("/library/qwen3/tags"))
    assert "qwen3:8b" in {variant.name for variant in variants}
    assert all(variant.size_bytes and variant.context and variant.inputs for variant in variants)
