"""Pieces shared by the windows."""

from collections.abc import Callable, Sequence
from typing import Any

from gi.repository import Adw, Gtk

_TOAST_SECONDS = 5
_CANCEL = "cancel"
_CONFIRM = "confirm"


class ChoiceRow(Adw.ComboRow):
    """Row with (label, value) items that reports only the changes made by the user."""

    def __init__(self, title: str, on_change: Callable[[], None] | None = None) -> None:
        super().__init__(title=title, sensitive=False)
        self.items: list[tuple[str, Any]] = []
        self._on_change = on_change
        self._filling = False
        self.connect("notify::selected", self._report_change)

    @property
    def values(self) -> list[Any]:
        return [value for _, value in self.items]

    @property
    def value(self) -> Any:
        position = self.get_selected()
        return self.items[position][1] if position < len(self.items) else None

    def fill(self, items: Sequence[tuple[str, Any]], current: Any = None) -> None:
        self._filling = True
        self.items = list(items)
        self.set_model(Gtk.StringList.new([label for label, _ in self.items]))
        self.set_selected(self.values.index(current) if current in self.values else 0)
        self.set_sensitive(len(self.items) > 1)
        self._filling = False

    def _report_change(self, *_: object) -> None:
        if self._on_change and not self._filling:
            self._on_change()


def show_toast(overlay: Adw.ToastOverlay, message: str) -> None:
    overlay.add_toast(Adw.Toast(title=message, use_markup=False, timeout=_TOAST_SECONDS))


def link_row(title: str, on_activate: Callable[[], None]) -> Adw.ActionRow:
    row = Adw.ActionRow(title=title, activatable=True)
    row.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
    row.connect("activated", lambda _row: on_activate())
    return row


def with_header(content: Gtk.Widget, header: Adw.HeaderBar | None = None) -> Adw.ToolbarView:
    view = Adw.ToolbarView(content=content)
    view.add_top_bar(header or Adw.HeaderBar())
    return view


def close_on_escape(window: Gtk.Window) -> None:
    trigger = Gtk.ShortcutTrigger.parse_string("Escape")
    shortcuts = Gtk.ShortcutController()
    shortcuts.add_shortcut(Gtk.Shortcut.new(trigger, Gtk.NamedAction.new("window.close")))
    window.add_controller(shortcuts)


def confirm_destructive(
    parent: Gtk.Widget, heading: str, body: str, action: str, on_confirm: Callable[[], None]
) -> None:
    dialog = Adw.AlertDialog(heading=heading, body=body, default_response=_CANCEL, close_response=_CANCEL)
    dialog.add_response(_CANCEL, "Cancelar")
    dialog.add_response(_CONFIRM, action)
    dialog.set_response_appearance(_CONFIRM, Adw.ResponseAppearance.DESTRUCTIVE)
    dialog.connect("response", lambda _dialog, response: response == _CONFIRM and on_confirm())
    dialog.present(parent)
