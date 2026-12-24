"""Keeps the favorites, the filter of the table and a copy of the library."""

import json
import sqlite3
from datetime import datetime, timedelta

from tropeiro.domain.catalog import CatalogModel

_MAX_AGE = timedelta(days=1)
_UPDATED_AT = "catalog-updated-at"
_ONLY_FAVORITES = "catalog-only-favorites"
_SAVE_SETTING = "REPLACE INTO setting (name, value) VALUES (?, ?)"
_SAVE_MODEL = "INSERT INTO catalog_model VALUES (?, ?, ?, ?, ?)"


class CatalogStore:
    def __init__(self, database: sqlite3.Connection) -> None:
        self._database = database

    @property
    def favorites(self) -> set[str]:
        return {row["model"] for row in self._database.execute("SELECT model FROM favorite")}

    def set_favorite(self, model: str, favorite: bool) -> None:
        add, remove = "INSERT OR IGNORE INTO favorite VALUES (?)", "DELETE FROM favorite WHERE model = ?"
        with self._database:
            self._database.execute(add if favorite else remove, (model,))

    @property
    def only_favorites(self) -> bool:
        return self._setting(_ONLY_FAVORITES) == str(True)

    @only_favorites.setter
    def only_favorites(self, value: bool) -> None:
        with self._database:
            self._database.execute(_SAVE_SETTING, (_ONLY_FAVORITES, str(value)))

    def load_models(self) -> list[CatalogModel]:
        rows = self._database.execute("SELECT * FROM catalog_model ORDER BY rowid")
        return [
            CatalogModel(
                name=row["name"],
                description=row["description"],
                parameter_sizes=tuple(json.loads(row["parameter_sizes"])),
                capabilities=tuple(json.loads(row["capabilities"])),
                downloads=row["downloads"],
            )
            for row in rows
        ]

    def save_models(self, models: list[CatalogModel], now: datetime) -> None:
        rows = [
            (
                model.name,
                model.description,
                json.dumps(model.parameter_sizes),
                json.dumps(model.capabilities),
                model.downloads,
            )
            for model in models
        ]
        with self._database:
            self._database.execute("DELETE FROM catalog_model")
            self._database.executemany(_SAVE_MODEL, rows)
            self._database.execute(_SAVE_SETTING, (_UPDATED_AT, now.isoformat()))

    def is_outdated(self, now: datetime) -> bool:
        updated_at = self._setting(_UPDATED_AT)
        return not updated_at or now - datetime.fromisoformat(updated_at) > _MAX_AGE

    def _setting(self, name: str) -> str | None:
        row = self._database.execute("SELECT value FROM setting WHERE name = ?", (name,)).fetchone()
        return row["value"] if row else None
