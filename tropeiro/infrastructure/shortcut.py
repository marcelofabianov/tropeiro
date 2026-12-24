"""The file that puts the application in the GNOME menu, with the profiles on the right button."""

from collections.abc import Sequence
from pathlib import Path

from gi.repository import GLib

OPEN_PROFILE_FLAG = "--open-profile"

_ROOT = Path(__file__).resolve().parents[2]
_TEMPLATE = _ROOT / "assets" / "tropeiro.desktop.in"
_LAST_AGENT = "Actions=last-agent;"

MenuAction = tuple[int, str]  # (id of the profile, text of the menu)


def default_file() -> Path:
    return Path(GLib.get_user_data_dir()) / "applications" / "io.github.marcelofabianov.Tropeiro.desktop"


class Shortcut:
    def __init__(self, file: Path | None = None) -> None:
        self.file = file or default_file()

    def install(self, actions: Sequence[MenuAction]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        # GNOME reads the file as soon as it changes, so it must never be there by halves.
        partial = self.file.with_suffix(".tmp")
        partial.write_text(_render(actions))
        partial.replace(self.file)

    def update(self, actions: Sequence[MenuAction]) -> None:
        """Only what "make install" created from this folder is changed."""
        if self.file.exists() and _quote_entry_point() in self.file.read_text():
            self.install(actions)


def _quote_entry_point() -> str:
    return f'"{_ROOT}/scripts/tropeiro"'


def _render(actions: Sequence[MenuAction]) -> str:
    names = "".join(f"profile-{profile_id};" for profile_id, _ in actions)
    content = _TEMPLATE.read_text().replace("@ROOT@", str(_ROOT)).replace(_LAST_AGENT, _LAST_AGENT + names)
    return content + "".join(_render_action(*action) for action in actions)


def _render_action(profile_id: int, text: str) -> str:
    name = text.replace("\\", "\\\\")
    command = f"{_quote_entry_point()} {OPEN_PROFILE_FLAG} {profile_id}"
    return f"\n[Desktop Action profile-{profile_id}]\nName={name}\nExec={command}\n"
