"""Folders that the agent uses besides the one of the project."""

from collections.abc import Callable, Sequence
from pathlib import Path

from gi.repository import Adw, Gtk


class ExtraDirectoriesRow(Adw.ExpanderRow):
    def __init__(self, on_add: Callable[[], None], on_change: Callable[[], None]) -> None:
        super().__init__(title="Pastas adicionais")
        self._on_change = on_change
        self.rows: dict[str, tuple[Adw.ActionRow, Gtk.Button]] = {}
        self.add_button = _flat_button("list-add-symbolic", "Adicionar uma pasta")
        self.add_button.connect("clicked", lambda _button: on_add())
        self.add_suffix(self.add_button)

    @property
    def directories(self) -> tuple[str, ...]:
        return tuple(self.rows)

    def fill(self, directories: Sequence[str]) -> None:
        """Does not report the change: only what the user does is reported."""
        for row, _ in self.rows.values():
            self.remove(row)
        self.rows = {directory: self._add_row(directory) for directory in directories}
        self._allow_expansion()

    def add(self, directory: str) -> None:
        if directory not in self.rows:
            self.rows[directory] = self._add_row(directory)
            self._allow_expansion()
            self.set_expanded(True)
            self._on_change()

    def _add_row(self, directory: str) -> tuple[Adw.ActionRow, Gtk.Button]:
        row = Adw.ActionRow(use_markup=False, title_lines=1, subtitle_lines=1)
        row.set_title(Path(directory).name or directory)
        row.set_subtitle(directory)
        button = _flat_button("list-remove-symbolic", "Tirar da lista")
        button.connect("clicked", lambda _button: self._drop(directory))
        row.add_suffix(button)
        self.add_row(row)
        return row, button

    def _drop(self, directory: str) -> None:
        row, _ = self.rows.pop(directory)
        self.remove(row)
        self._allow_expansion()
        self._on_change()

    def _allow_expansion(self) -> None:
        self.set_enable_expansion(bool(self.rows))


def _flat_button(icon: str, tooltip: str) -> Gtk.Button:
    button = Gtk.Button(icon_name=icon, tooltip_text=tooltip, valign=Gtk.Align.CENTER)
    button.add_css_class("flat")
    return button
