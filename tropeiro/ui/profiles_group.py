"""Saved profiles, each one a click away from the agent."""

from collections.abc import Callable, Sequence

from gi.repository import Adw, Gtk

from tropeiro.domain.agent import Origin
from tropeiro.domain.profile import Profile
from tropeiro.ui.labels import describe_cloud, describe_profile, explain_profile

_CLOUD_ICON = "weather-overcast-symbolic"  # the theme has no other cloud

OnProfile = Callable[[Profile], None]


class ProfilesGroup(Adw.PreferencesGroup):
    """Hidden while there are no profiles."""

    def __init__(self, on_open: OnProfile, on_edit: OnProfile, on_delete: OnProfile) -> None:
        super().__init__(title="Perfis", visible=False)
        self._on_open = on_open
        self._on_edit = on_edit
        self._on_delete = on_delete
        self.rows: dict[str, tuple[Adw.ActionRow, Gtk.Button, Gtk.Button]] = {}
        self.clouds: dict[str, Gtk.Image] = {}

    def show_profiles(self, profiles: Sequence[Profile]) -> None:
        for row, *_ in self.rows.values():
            self.remove(row)
        self.clouds = {}
        self.rows = {profile.name: self._add_row(profile) for profile in profiles}
        self.set_visible(bool(profiles))

    def _add_row(self, profile: Profile) -> tuple[Adw.ActionRow, Gtk.Button, Gtk.Button]:
        choice = profile.choice
        row = Adw.ActionRow(use_markup=False, activatable=True, tooltip_text=explain_profile(choice))
        row.set_title(profile.name)
        row.set_subtitle(describe_profile(choice))
        row.connect("activated", lambda _row: self._on_open(profile))
        if choice.origin is Origin.ACCOUNT:
            cloud = Gtk.Image(icon_name=_CLOUD_ICON, tooltip_text=describe_cloud(choice.agent))
            self.clouds[profile.name] = cloud
            row.add_suffix(cloud)
        edit = _create_button("document-edit-symbolic", "Editar o perfil", self._on_edit, profile)
        delete = _create_button("user-trash-symbolic", "Apagar o perfil", self._on_delete, profile)
        row.add_suffix(edit)
        row.add_suffix(delete)
        self.add(row)
        return row, edit, delete


def _create_button(icon: str, tooltip: str, on_click: OnProfile, profile: Profile) -> Gtk.Button:
    button = Gtk.Button(icon_name=icon, valign=Gtk.Align.CENTER, tooltip_text=tooltip)
    button.add_css_class("flat")
    button.connect("clicked", lambda _button: on_click(profile))
    return button
