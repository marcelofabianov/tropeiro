"""Keeps the profiles."""

import sqlite3

from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.profile import Profile, clean_name, is_same_name
from tropeiro.infrastructure.choice_store import (
    CHOICE_COLUMNS,
    CHOICE_PARAMETERS,
    flatten_choice,
    parse_choice,
)

_SAVE = f"REPLACE INTO profile (id, name, {CHOICE_COLUMNS}) VALUES (:id, :name, {CHOICE_PARAMETERS})"

_UPDATE = f"UPDATE profile SET (name, {CHOICE_COLUMNS}) = (:name, {CHOICE_PARAMETERS}) WHERE id = :id"


class ProfileStore:
    def __init__(self, database: sqlite3.Connection) -> None:
        self._database = database

    def load(self) -> list[Profile]:
        rows = self._database.execute("SELECT * FROM profile").fetchall()
        profiles = [Profile(row["id"], row["name"], choice) for row in rows if (choice := parse_choice(row))]
        return sorted(profiles, key=lambda profile: profile.name.casefold())

    def find(self, profile_id: int) -> Profile | None:
        return next((profile for profile in self.load() if profile.id == profile_id), None)

    def save(self, name: str, choice: LaunchChoice) -> None:
        """Replaces the profile that has the same name."""
        rows = self._database.execute("SELECT id, name FROM profile").fetchall()
        profile_id = next((row["id"] for row in rows if is_same_name(row["name"], name)), None)
        with self._database:
            self._database.execute(
                _SAVE, {"id": profile_id, "name": clean_name(name), **flatten_choice(choice)}
            )

    def update(self, profile: Profile) -> None:
        """Unlike save, it fails if another profile has the name."""
        values = {"id": profile.id, "name": clean_name(profile.name), **flatten_choice(profile.choice)}
        with self._database:
            self._database.execute(_UPDATE, values)

    def delete(self, profile_id: int) -> None:
        with self._database:
            self._database.execute("DELETE FROM profile WHERE id = ?", (profile_id,))
