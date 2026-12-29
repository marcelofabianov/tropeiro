"""Button with the folders where agents were opened lately."""

from collections.abc import Callable, Sequence
from pathlib import Path

from gi.repository import Adw, Gtk

_WIDTH = 360


class RecentDirectoriesButton(Adw.Bin):
    """Hidden while there are no folders."""

    def __init__(self, directories: Sequence[str], on_pick: Callable[[str], None]) -> None:
        super().__init__(visible=bool(directories), valign=Gtk.Align.CENTER)
        self._on_pick = on_pick
        self._list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, width_request=_WIDTH)
        self._list.add_css_class("boxed-list")
        self.rows = {directory: self._add_row(directory) for directory in directories}
        self._popover = Gtk.Popover(child=self._list)
        button = Gtk.MenuButton(
            icon_name="document-open-recent-symbolic", tooltip_text="Pastas recentes", popover=self._popover
        )
        button.add_css_class("flat")
        self.set_child(button)

    def _add_row(self, directory: str) -> Adw.ActionRow:
        row = Adw.ActionRow(use_markup=False, activatable=True, title_lines=1, subtitle_lines=1)
        row.set_title(Path(directory).name or directory)
        row.set_subtitle(directory)
        row.connect("activated", lambda _row: self._pick(directory))
        self._list.append(row)
        return row

    def _pick(self, directory: str) -> None:
        self._popover.popdown()
        self._on_pick(directory)
