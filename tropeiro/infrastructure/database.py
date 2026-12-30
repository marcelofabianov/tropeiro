"""SQLite file with the choices of the user. Only the main thread uses it."""

import sqlite3
from pathlib import Path

from gi.repository import GLib

_MIGRATIONS = (  # never change one that was released: add another
    """
    CREATE TABLE agent_choice (
        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
        agent TEXT NOT NULL UNIQUE,
        origin TEXT NOT NULL,
        directory TEXT NOT NULL,
        model TEXT,
        effort TEXT,
        permission TEXT NOT NULL,
        session TEXT NOT NULL,
        context_tokens INTEGER CHECK (context_tokens > 0)
    ) STRICT;
    CREATE TABLE favorite (model TEXT PRIMARY KEY) STRICT;
    CREATE TABLE setting (name TEXT PRIMARY KEY, value TEXT NOT NULL) STRICT;
    CREATE TABLE catalog_model (
        name TEXT PRIMARY KEY,
        description TEXT NOT NULL,
        parameter_sizes TEXT NOT NULL,
        capabilities TEXT NOT NULL,
        downloads INTEGER NOT NULL
    ) STRICT;
    """,
    # AUTOINCREMENT: the menu of GNOME may still show a deleted profile, and its id must not open another.
    """
    CREATE TABLE profile (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        agent TEXT NOT NULL,
        origin TEXT NOT NULL,
        directory TEXT NOT NULL,
        model TEXT,
        effort TEXT,
        permission TEXT NOT NULL,
        session TEXT NOT NULL,
        context_tokens INTEGER CHECK (context_tokens > 0)
    ) STRICT;
    """,
    """
    CREATE TABLE recent_directory (
        sequence INTEGER PRIMARY KEY AUTOINCREMENT,
        directory TEXT NOT NULL UNIQUE
    ) STRICT;
    REPLACE INTO recent_directory (directory) SELECT directory FROM agent_choice ORDER BY sequence;
    """,
    """
    ALTER TABLE agent_choice ADD COLUMN extra_directories TEXT NOT NULL DEFAULT '[]';
    ALTER TABLE profile ADD COLUMN extra_directories TEXT NOT NULL DEFAULT '[]';
    """,
    """
    ALTER TABLE agent_choice ADD COLUMN worktree INTEGER NOT NULL DEFAULT 0;
    ALTER TABLE profile ADD COLUMN worktree INTEGER NOT NULL DEFAULT 0;
    """,
    """
    ALTER TABLE agent_choice ADD COLUMN place TEXT NOT NULL DEFAULT 'automatic';
    ALTER TABLE profile ADD COLUMN place TEXT NOT NULL DEFAULT 'automatic';
    """,
)


def default_file() -> Path:
    return Path(GLib.get_user_data_dir()) / "tropeiro" / "tropeiro.db"


def open_database(file: Path | None = None) -> sqlite3.Connection:
    """A damaged file is set aside. Without a usable folder, the choices last until the app closes."""
    file = file or default_file()
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        return _connect(file)
    except (OSError, sqlite3.OperationalError):
        return _connect(":memory:")
    except sqlite3.DatabaseError:
        file.replace(file.with_suffix(".damaged"))
        return _connect(file)


def _connect(file: Path | str) -> sqlite3.Connection:
    connection = sqlite3.connect(file)
    connection.row_factory = sqlite3.Row
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    for number, script in enumerate(_MIGRATIONS[version:], start=version + 1):
        connection.executescript(f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;")
    return connection
