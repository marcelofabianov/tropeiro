"""SQLite in a temporary folder."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.catalog import CatalogModel
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.place import Place
from tropeiro.domain.profile import Profile
from tropeiro.infrastructure.catalog_store import CatalogStore
from tropeiro.infrastructure.choice_store import ChoiceStore, decode_choice, encode_choice
from tropeiro.infrastructure.database import _MIGRATIONS, open_database
from tropeiro.infrastructure.profile_store import ProfileStore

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


def test_keeps_the_folders_the_worktree_and_the_place(file):
    choice = LaunchChoice(
        Agent.CLAUDE,
        Origin.ACCOUNT,
        "/a",
        extra_directories=("/lib", "/my 'docs'"),
        worktree=True,
        place=Place.ORCA,
    )
    database = open_database(file)
    ChoiceStore(database).save(choice)
    ProfileStore(database).save("a", choice)
    assert ChoiceStore(open_database(file)).load().last == choice
    assert ProfileStore(open_database(file)).load()[0].choice == choice
    assert decode_choice(encode_choice(choice)) == choice


@pytest.mark.parametrize("damaged", ["", "5", "{"])
def test_ignores_damaged_extra_directories(file, damaged):
    database = open_database(file)
    ChoiceStore(database).save(LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/a"))
    database.execute("UPDATE agent_choice SET extra_directories = ?", (damaged,))
    assert ChoiceStore(database).load().last is None


def test_ignores_a_choice_that_is_no_longer_valid(file):
    database = open_database(file)
    ChoiceStore(database).save(LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b"))
    database.execute("UPDATE agent_choice SET permission = 'removed'")
    assert ChoiceStore(database).load().last is None


def test_keeps_the_last_five_folders_that_still_exist(file, tmp_path):
    folders = [tmp_path / name for name in "abcdefg"]
    for folder in folders:
        folder.mkdir()
    a, b, c, d, e, f, g = map(str, folders)
    store = ChoiceStore(open_database(file))
    for agent, folder in ((Agent.CODEX, a), *((Agent.CLAUDE, folder) for folder in (b, c, d, e, f, g, b))):
        store.save(LaunchChoice(agent, Origin.ACCOUNT, folder))
    assert ChoiceStore(open_database(file)).load_recent_directories() == [b, g, f, e, d]
    folders[6].rmdir()
    assert store.load_recent_directories() == [b, f, e, d, c]


def test_the_folders_start_with_those_of_the_previous_version(file, tmp_path):
    file.parent.mkdir()
    old = sqlite3.connect(file)
    old.executescript(f"{_MIGRATIONS[0]} {_MIGRATIONS[1]} PRAGMA user_version = 2;")
    (tmp_path / "other").mkdir()
    for agent, folder in (("codex", tmp_path), ("claude", tmp_path / "other"), ("opencode", tmp_path)):
        old.execute(
            "INSERT INTO agent_choice (agent, origin, directory, permission, session) VALUES (?, ?, ?, ?, ?)",
            (agent, "account", str(folder), "default", "new"),
        )
    old.commit()
    old.close()
    store = ChoiceStore(open_database(file))
    assert store.load_recent_directories() == [str(tmp_path), str(tmp_path / "other")]
    assert store.load().last == LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, str(tmp_path / "other"))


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


def test_profiles_are_replaced_by_name_and_ids_are_not_reused(file):
    codex = LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b")
    claude = LaunchChoice(
        Agent.CLAUDE, Origin.OLLAMA, "/a", "q:1", "high", Permission.PLAN, Session.PICK, 65536
    )
    store = ProfileStore(open_database(file))
    store.save("zoo", codex)
    store.save("Água", codex)
    store.save("água ", claude)
    water, zoo = sorted(ProfileStore(open_database(file)).load(), key=lambda profile: -profile.id)
    assert (water.name, water.choice, zoo.name, zoo.choice) == ("água", claude, "zoo", codex)
    store.delete(water.id)
    store.save("new", codex)
    assert store.find(water.id) is None
    assert [profile.name for profile in store.load()] == ["new", "zoo"]


def test_changing_a_profile_never_replaces_another(file):
    codex = LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b")
    store = ProfileStore(open_database(file))
    store.save("a", codex)
    store.save("b", codex)
    a, b = store.load()
    with pytest.raises(sqlite3.IntegrityError):
        store.update(Profile(a.id, "b", codex))
    changed = Profile(a.id, "c", LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/c", place=Place.ORCA))
    store.update(changed)
    assert store.load() == [b, changed]


def test_a_file_of_the_first_version_keeps_its_data(file):
    file.parent.mkdir()
    old = sqlite3.connect(file)
    old.executescript(f"{_MIGRATIONS[0]} PRAGMA user_version = 1; INSERT INTO favorite VALUES ('a');")
    old.close()
    database = open_database(file)
    assert CatalogStore(database).favorites == {"a"}
    assert ProfileStore(database).load() == []


def test_what_version_1_0_0_saved_opens_as_before(file):
    file.parent.mkdir()
    old = sqlite3.connect(file)
    old.executescript(f"{' '.join(_MIGRATIONS[:5])} PRAGMA user_version = 5;")
    columns = "agent, origin, directory, permission, session, extra_directories, worktree"
    values = "'claude', 'account', '/a', 'plan', 'new', '[\"/b\"]', 1"
    old.executescript(
        f"INSERT INTO agent_choice ({columns}) VALUES ({values});"
        f"INSERT INTO profile (name, {columns}) VALUES ('Site', {values});"
    )
    old.close()
    choice = LaunchChoice(
        Agent.CLAUDE,
        Origin.ACCOUNT,
        "/a",
        permission=Permission.PLAN,
        extra_directories=("/b",),
        worktree=True,
        place=Place.AUTOMATIC,
    )
    database = open_database(file)
    assert ChoiceStore(database).load().last == choice
    assert [(item.name, item.choice) for item in ProfileStore(database).load()] == [("Site", choice)]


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
