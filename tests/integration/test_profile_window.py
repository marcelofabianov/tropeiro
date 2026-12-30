"""Editing a profile that already exists."""

from dataclasses import replace

import pytest

from tests.support.agents import choose, ready
from tests.support.fake_ollama import THINKER
from tests.support.gtk import find_window, wait_until
from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.place import Place
from tropeiro.infrastructure import agent_launcher
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.ui.profile_window import ProfileWindow

pytestmark = pytest.mark.integration


@pytest.fixture
def full(project, tmp_path):
    """Nothing in it is a default of the window."""
    (project / ".git").mkdir()
    (tmp_path / "library").mkdir()
    return LaunchChoice(
        Agent.CLAUDE,
        Origin.ACCOUNT,
        str(project),
        "opus",
        "high",
        Permission.PLAN,
        Session.NEW,
        extra_directories=(str(tmp_path / "library"),),
        worktree=True,
        place=Place.GHOSTTY,
    )


@pytest.fixture
def local(project):
    return LaunchChoice(
        Agent.CLAUDE, Origin.OLLAMA, str(project), THINKER, "on", Permission.PLAN, context_tokens=65536
    )


@pytest.fixture
def edit(window, backend, places):
    opened = []

    def open_window(choice, name="Site"):
        backend.profiles.save(name, choice)
        window._on_profiles_changed()
        _, button, _ = window.profiles_group.rows[name]
        button.emit("clicked")
        opened.append(find_window(ProfileWindow))
        return opened[-1]

    yield open_window
    for editor in opened:
        editor.close()


def test_starts_with_everything_from_the_profile(edit, full, backend, project):
    backend.choices.save(LaunchChoice(Agent.CODEX, Origin.ACCOUNT, str(project)))  # the last launch
    editor = edit(full)
    assert ready(editor)
    assert editor.name.get_text() == "Site"
    assert editor._read_choice() == full
    assert not editor.open_button.get_visible()
    assert not editor.banner.get_revealed()


def test_saves_in_the_same_profile(edit, full, window, backend):
    backend.shortcut.install([])
    editor = edit(full)
    assert ready(editor)
    (before,) = backend.profiles.load()
    choose(editor, editor.models, "sonnet")
    editor.name.set_text(" New  name ")
    assert editor.save_button.get_sensitive()
    editor.save_button.emit("clicked")
    assert wait_until(lambda: find_window(ProfileWindow) is None)
    (after,) = backend.profiles.load()
    assert (after.id, after.name, after.choice) == (before.id, "New name", replace(full, model="sonnet"))
    assert list(window.profiles_group.rows) == ["New name"]
    assert "Name=New name (nuvem)" in backend.shortcut.file.read_text()
    assert backend.choices.load().last is None


def test_the_name_may_only_change_its_capital_letters(edit, full, backend):
    editor = edit(full)
    assert ready(editor)
    editor.name.set_text("SITE")
    assert editor.save_button.get_sensitive()
    editor.save_button.emit("clicked")
    assert [profile.name for profile in backend.profiles.load()] == ["SITE"]


def test_the_name_of_another_profile_is_refused(edit, full, local, backend):
    backend.profiles.save("Other", local)
    editor = edit(full)
    assert ready(editor)
    editor.name.set_text("other")
    assert not editor.save_button.get_sensitive()
    assert "Other já existe" in editor.name_group.get_description()
    choose(editor, editor.models, "sonnet")  # another answer must not allow it
    assert not editor.save_button.get_sensitive()
    editor.name.set_text("  ")
    assert not editor.save_button.get_sensitive()
    editor.name.set_text("Site 2")
    assert editor.save_button.get_sensitive()
    assert not editor.name_group.get_description()
    assert {profile.name for profile in backend.profiles.load()} == {"Other", "Site"}


def test_closing_without_saving_changes_nothing(edit, full, backend):
    editor = edit(full)
    assert ready(editor)
    before = backend.profiles.load()
    choose(editor, editor.models, "sonnet")
    editor.name.set_text("Other")
    editor.close()
    assert backend.profiles.load() == before


def test_a_failure_to_save_keeps_the_window(edit, full, backend, monkeypatch):
    messages = []
    monkeypatch.setattr("tropeiro.ui.profile_window.show_toast", lambda _overlay, text: messages.append(text))
    editor = edit(full)
    assert ready(editor)
    backend.database.execute("PRAGMA query_only = 1")
    editor.save_button.emit("clicked")
    backend.database.execute("PRAGMA query_only = 0")
    assert "Não foi possível salvar" in messages[0]
    assert find_window(ProfileWindow) is editor


@pytest.mark.parametrize(
    ("change", "excerpt"),
    [
        ({"model": "gone"}, "O modelo gone"),
        ({"effort": "gone"}, "O raciocínio"),
        ({"directory": "/does/not/exist"}, "A pasta /does/not/exist"),
        ({"extra_directories": ("/gone",)}, "A pasta adicional /gone"),
    ],
)
def test_warns_about_what_no_longer_exists(edit, full, change, excerpt):
    editor = edit(replace(full, **change))
    assert ready(editor)
    assert editor.banner.get_revealed()
    assert excerpt in editor.banner.get_title()


def test_a_missing_folder_is_not_replaced(edit, full, project):
    editor = edit(replace(full, directory="/does/not/exist"))
    assert ready(editor)
    assert editor._read_choice().directory == "/does/not/exist"
    editor._show_directory(str(project))
    assert not editor.banner.get_revealed()


def test_warns_about_a_removed_agent(edit, full, monkeypatch):
    monkeypatch.setattr("tropeiro.ui.agent_window.installed_agents", lambda: [Agent.CODEX])
    editor = edit(full)
    assert ready(editor)
    assert "Claude Code" in editor.banner.get_title()
    assert editor.directory == full.directory


def test_without_ollama_a_local_profile_keeps_its_model(edit, local, backend):
    backend.api = OllamaApi("http://127.0.0.1:9")
    editor = edit(local)
    assert ready(editor)
    assert editor._read_choice() == local
    assert not editor.banner.get_revealed()


def test_with_ollama_a_local_profile_offers_the_others(edit, local):
    editor = edit(local)
    assert ready(editor)
    assert editor._read_choice() == local
    assert len(editor.models.values) > 1


def test_a_removed_place_stays_until_another_is_chosen(edit, full, monkeypatch):
    monkeypatch.setattr(agent_launcher, "is_installed", lambda place: place is not Place.GHOSTTY)
    editor = edit(full)
    assert ready(editor)
    assert editor.places.value is Place.GHOSTTY


def test_the_row_is_short_and_shows_the_cloud(window, backend, full, local):
    backend.profiles.save("cloud", full)
    backend.profiles.save("local", local)
    window._on_profiles_changed()
    cloud_row, local_row = (window.profiles_group.rows[name][0] for name in ("cloud", "local"))
    assert cloud_row.get_subtitle() == "Claude Code - opus"
    assert local_row.get_subtitle() == f"Claude Code - {THINKER}"
    assert full.directory in cloud_row.get_tooltip_text()
    clouds = window.profiles_group.clouds
    assert list(clouds) == ["cloud"]
    assert clouds["cloud"].get_tooltip_text() == "Nuvem: o conteúdo do projeto é enviado à Anthropic"
