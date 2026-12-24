"""Rules 1 and 2 of AGENTS.md: layers, and size of files and functions."""

import ast
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[2]
SOURCES = sorted((ROOT / "tropeiro").rglob("*.py"))
MAX_FUNCTION_LINES = 30
MAX_FILE_LINES = 400
FORBIDDEN = {
    "domain": ("gi", "tropeiro.infrastructure", "tropeiro.ui", "tropeiro.app"),
    "infrastructure": ("tropeiro.ui", "tropeiro.app"),
    "ui": ("tropeiro.app",),
}


def imports_of(file: Path) -> set[str]:
    nodes = list(ast.walk(ast.parse(file.read_text())))
    names = {alias.name for node in nodes if isinstance(node, ast.Import) for alias in node.names}
    return names | {node.module for node in nodes if isinstance(node, ast.ImportFrom) and node.module}


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_layer_does_not_import_the_outer_ones(layer):
    files = [file for file in SOURCES if file.parent.name == layer]
    violations = {
        (file.name, name)
        for file in files
        for name in imports_of(file)
        if any(name == banned or name.startswith(f"{banned}.") for banned in FORBIDDEN[layer])
    }
    assert files
    assert not violations


def test_functions_and_files_are_short():
    long_functions = [
        f"{file.name}:{node.lineno} {node.name}"
        for file in SOURCES
        for node in ast.walk(ast.parse(file.read_text()))
        if isinstance(node, ast.FunctionDef) and node.end_lineno - node.lineno >= MAX_FUNCTION_LINES
    ]
    long_files = [file.name for file in SOURCES if len(file.read_text().splitlines()) > MAX_FILE_LINES]
    assert not long_functions
    assert not long_files
