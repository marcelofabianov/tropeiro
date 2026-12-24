"""SQLite in a temporary folder."""

from datetime import UTC, datetime, timedelta

import pytest

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.catalog import CatalogModel
from tropeiro.domain.launch import LaunchChoice
from tropeiro.infrastructure.catalog_store import CatalogStore
from tropeiro.infrastructure.choice_store import ChoiceStore
from tropeiro.infrastructure.database import open_database

pytestmark = pytest.mark.integration

NOW = datetime(2026, 1, 15, 12, tzinfo=UTC)


@pytest.fixture
def file(tmp_path):
    return tmp_path / "new" / "tropeiro.db"


def test_keeps_the_choice_of_each_agent(file):
    claude = LaunchChoice(
        Agent.CLAUDE, Origin.OLLAMA, "/a", "q:1", "high", Permission.PLAN, Session.PICK, 65536
    )
    codex = LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b")
    store = ChoiceStore(open_database(file))
    for choice in (codex, claude, codex):
        store.save(choice)
    saved = ChoiceStore(open_database(file)).load()
    assert saved.last == codex
    assert saved.by_agent == {Agent.CLAUDE: claude, Agent.CODEX: codex}


def test_ignores_a_choice_that_is_no_longer_valid(file):
    database = open_database(file)
    ChoiceStore(database).save(LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b"))
    database.execute("UPDATE agent_choice SET permission = 'removed'")
    assert ChoiceStore(database).load().last is None


def test_keeps_favorites_filter_and_library(file):
    store = CatalogStore(open_database(file))
    models = [CatalogModel("b", "x", ("1b", "2b"), ("tools",), 7), CatalogModel("a")]
    assert store.is_outdated(NOW)
    assert not store.only_favorites
    store.set_favorite("a", True)
    store.set_favorite("a", True)
    store.set_favorite("b", True)
    store.set_favorite("b", False)
    store.only_favorites = True
    store.save_models([CatalogModel("old")], NOW)
    store.save_models(models, NOW)
    reopened = CatalogStore(open_database(file))
    assert reopened.favorites == {"a"}
    assert reopened.only_favorites
    assert reopened.load_models() == models
    assert not reopened.is_outdated(NOW + timedelta(hours=23))
    assert reopened.is_outdated(NOW + timedelta(hours=25))


def test_damaged_file_is_set_aside(file):
    file.parent.mkdir()
    file.write_text("this is not a database, " * 99)
    CatalogStore(open_database(file)).set_favorite("a", True)
    assert CatalogStore(open_database(file)).favorites == {"a"}
    assert file.with_suffix(".damaged").read_text().startswith("this is not")


def test_without_a_usable_folder_it_still_works(tmp_path):
    blocked = tmp_path / "file"
    blocked.touch()
    store = CatalogStore(open_database(blocked / "tropeiro.db"))
    store.set_favorite("a", True)
    assert store.favorites == {"a"}
