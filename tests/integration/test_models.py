"""Models in memory and on disk, and the GPU."""

import pytest

from tests.support.fake_ollama import LOADED_MARKUP, MARKUP, PLAIN, THINKER
from tests.support.gtk import find_window, let_pass, wait_until
from tropeiro.infrastructure.gpu import GpuUsage
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.models_window import ModelsWindow

pytestmark = pytest.mark.integration


@pytest.fixture
def models(running_window):
    running_window.models_row.emit("activated")
    window = find_window(ModelsWindow)
    assert wait_until(lambda: window.rows)
    yield window
    dialog = window.get_visible_dialog()
    if dialog:
        dialog.force_close()
    window.close()


def ask_to_delete(window, name):
    window.rows[name][1].emit("clicked")
    assert wait_until(lambda: window.get_visible_dialog() is not None)
    return window.get_visible_dialog()


def test_lists_what_is_in_memory(running_window):
    texts = [row.get_subtitle() for row, _ in running_window.loaded.rows.values()]
    assert texts == ["7,7 GB na GPU · sai em 4 min", "4,0 GB, 25% na GPU · sem prazo para sair"]


def test_unloads_only_the_chosen_one(running_window, ollama):
    running_window.loaded.rows[THINKER][1].emit("clicked")
    assert wait_until(lambda: list(running_window.loaded.rows) == [LOADED_MARKUP])
    assert ollama.changes == [("/api/generate", {"model": THINKER, "keep_alive": 0})]


def test_error_when_unloading_frees_the_button(running_window, ollama):
    ollama.failing = True
    button = running_window.loaded.rows[LOADED_MARKUP][1]
    button.emit("clicked")
    assert not button.get_sensitive()
    assert wait_until(lambda: not running_window.loaded.unloading and button.get_sensitive())
    assert LOADED_MARKUP in running_window.loaded.rows


def test_lists_the_disk_from_the_largest(models):
    assert list(models.rows) == [MARKUP, THINKER, PLAIN]
    assert models.rows[THINKER][0].get_subtitle() == "6,6 GB em disco · 9.0B de parâmetros"


def test_loaded_model_cannot_be_deleted(models, ollama):
    models.rows[THINKER][1].emit("clicked")
    let_pass(0.3)
    assert models.get_visible_dialog() is None
    assert not ollama.changes


def test_canceling_deletes_nothing(models, ollama):
    dialog = ask_to_delete(models, MARKUP)
    assert "x<b>&y (9,6 GB)" in dialog.get_body()
    assert dialog.get_default_response() == "cancel"
    dialog.close()
    assert wait_until(lambda: models.get_visible_dialog() is None)
    assert not ollama.changes


def test_deletes_only_the_chosen_one(models, ollama):
    ask_to_delete(models, MARKUP).emit("response", "confirm")
    assert not models.rows[MARKUP][1].get_sensitive()
    assert wait_until(lambda: list(models.rows) == [THINKER, PLAIN])
    assert ollama.changes == [("/api/delete", {"model": MARKUP})]


def test_error_when_deleting_keeps_the_model(models, ollama):
    ollama.failing = True
    ask_to_delete(models, MARKUP).emit("response", "confirm")
    assert wait_until(lambda: not models.deleting and models.rows[MARKUP][1].get_sensitive())
    assert ollama.changes


def test_empty_disk_and_silent_api(models, ollama):
    ollama.installed.clear()
    models.reload()
    assert wait_until(lambda: models.group.get_description() == "Nenhum modelo instalado.")
    models._api = OllamaApi("http://127.0.0.1:9")
    models.reload()
    assert wait_until(lambda: "Não foi possível" in models.group.get_description())


def test_gpu_shows_only_what_is_known(window):
    group = window.gpu_group
    group.show_usage(GpuUsage(75, 6_000_000_000, 12_000_000_000))
    assert (group.load.get_subtitle(), group.load.bar.get_fraction()) == ("75%", 0.75)
    assert (group.memory.get_subtitle(), group.memory.bar.get_fraction()) == ("6,0 GB de 12,0 GB", 0.5)
    group.show_usage(GpuUsage(None, 1, 2))
    assert not group.load.get_visible()
    assert group.memory.get_visible()
    group.show_usage(GpuUsage())
    assert not group.get_visible()
