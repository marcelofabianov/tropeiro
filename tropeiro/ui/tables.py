"""Tables with typed rows."""

from collections.abc import Callable
from typing import Any

from gi.repository import GObject, Gtk, Pango

_CELL_MARGIN = 6


class TableRow(GObject.Object):
    """Carries a value of the domain into a GTK list."""

    def __init__(self, value: Any) -> None:
        super().__init__()
        self.value = value


def text_column(
    title: str,
    text: Callable[[Any], str],
    sort_key: Callable[[Any], Any] | None = None,
    tooltip: Callable[[Any], str] | None = None,
) -> Gtk.ColumnViewColumn:
    """The column with a tooltip takes the free space and cuts long texts."""

    def create(label: Gtk.Label) -> None:
        label.set_xalign(0)
        label.set_ellipsize(Pango.EllipsizeMode.END if tooltip else Pango.EllipsizeMode.NONE)

    def show(label: Gtk.Label, value: Any) -> None:
        label.set_text(text(value))
        label.set_tooltip_text(tooltip(value) if tooltip else None)

    column = widget_column(title, Gtk.Label, create, show)
    column.set_expand(tooltip is not None)
    if sort_key:
        column.set_sorter(Gtk.CustomSorter.new(lambda a, b, _data: _compare(sort_key, a, b)))
    return column


def widget_column(
    title: str,
    widget: type[Gtk.Widget],
    create: Callable[[Any], None],
    show: Callable[[Any, Any], None],
) -> Gtk.ColumnViewColumn:
    """The widgets are reused while the table scrolls: show() must set everything that varies."""

    def setup(_factory: Gtk.SignalListItemFactory, cell: Gtk.ListItem) -> None:
        child = widget(margin_top=_CELL_MARGIN, margin_bottom=_CELL_MARGIN)
        create(child)
        cell.set_child(child)

    def bind(_factory: Gtk.SignalListItemFactory, cell: Gtk.ListItem) -> None:
        show(cell.get_child(), cell.get_item().value)

    factory = Gtk.SignalListItemFactory()
    factory.connect("setup", setup)
    factory.connect("bind", bind)
    return Gtk.ColumnViewColumn(title=title, factory=factory, resizable=True)


def _compare(key: Callable[[Any], Any], first: TableRow, second: TableRow) -> int:
    a, b = key(first.value), key(second.value)
    return (a > b) - (a < b)
