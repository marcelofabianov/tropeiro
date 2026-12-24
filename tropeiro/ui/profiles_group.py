"""Saved profiles, each one a click away from the terminal."""

from collections.abc import Callable, Sequence

from gi.repository import Adw, Gtk

from tropeiro.domain.profile import Profile
from tropeiro.ui.labels import describe_profile


class ProfilesGroup(Adw.PreferencesGroup):
    """Hidden while there are no profiles."""

    def __init__(self, on_open: Callable[[Profile], None], on_delete: Callable[[Profile], None]) -> None:
        super().__init__(title="Perfis", visible=False)
        self._on_open = on_open
        self._on_delete = on_delete
        self.rows: dict[str, tuple[Adw.ActionRow, Gtk.Button]] = {}

    def show_profiles(self, profiles: Sequence[Profile]) -> None:
        for row, _ in self.rows.values():
            self.remove(row)
        self.rows = {profile.name: self._add_row(profile) for profile in profiles}
        self.set_visible(bool(profiles))

    def _add_row(self, profile: Profile) -> tuple[Adw.ActionRow, Gtk.Button]:
        row = Adw.ActionRow(use_markup=False, activatable=True, tooltip_text="Abrir no terminal")
        row.set_title(profile.name)
        row.set_subtitle(describe_profile(profile.choice))
        row.connect("activated", lambda _row: self._on_open(profile))
        button = Gtk.Button(
            icon_name="user-trash-symbolic", valign=Gtk.Align.CENTER, tooltip_text="Apagar o perfil"
        )
        button.add_css_class("flat")
        button.connect("clicked", lambda _button: self._on_delete(profile))
        row.add_suffix(button)
        self.add(row)
        return row, button
