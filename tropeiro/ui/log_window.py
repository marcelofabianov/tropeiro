"""Last lines of the service log."""

from gi.repository import Adw, GLib, Gtk

from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.infrastructure.process import CommandResult
from tropeiro.ui.widgets import close_on_escape, with_header

_MARGIN = 12
_FOLLOW_END_MS = 500


class LogWindow(Adw.Window):
    def __init__(self, parent: Gtk.Window, journal: ServiceJournal) -> None:
        super().__init__(title="Logs do Ollama", transient_for=parent, default_width=900, default_height=600)
        self._journal = journal
        self._following_end = False
        self._scroll_pending = False
        self._follow_timer = 0
        self.text = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            monospace=True,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            left_margin=_MARGIN,
            right_margin=_MARGIN,
            top_margin=_MARGIN,
            bottom_margin=_MARGIN,
        )
        self.reload_button = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Atualizar")
        self.reload_button.connect("clicked", lambda _button: self.reload())
        self._build()
        self.reload()

    def _build(self) -> None:
        header = Adw.HeaderBar()
        header.pack_start(self.reload_button)
        scroller = Gtk.ScrolledWindow(child=self.text, vexpand=True)
        self.position = scroller.get_vadjustment()
        self.position.connect("changed", self._on_size_changed)
        self.set_content(with_header(scroller, header))
        close_on_escape(self)

    def reload(self) -> None:
        self.reload_button.set_sensitive(False)
        self._journal.read(self._on_read)

    def _on_read(self, result: CommandResult) -> None:
        self.reload_button.set_sensitive(True)
        text = result.output or result.error or "Nenhum registro encontrado."
        if not result.ok:
            text = f"Não foi possível ler os logs: {result.error or 'o comando falhou.'}"
        self.text.get_buffer().set_text(text)
        self._follow_end()

    def _follow_end(self) -> None:
        self._following_end = True
        if self._follow_timer:
            GLib.source_remove(self._follow_timer)
        self._follow_timer = GLib.timeout_add(_FOLLOW_END_MS, self._stop_following)
        self._on_size_changed(self.position)

    def _stop_following(self) -> bool:
        self._scroll_to_end()
        self._following_end = False
        self._follow_timer = 0
        return GLib.SOURCE_REMOVE

    def _on_size_changed(self, _position: Gtk.Adjustment) -> None:
        # GTK measures the text little by little, and undoes a scroll made while it measures.
        if self._following_end and not self._scroll_pending:
            self._scroll_pending = True
            GLib.idle_add(self._scroll_to_end)

    def _scroll_to_end(self) -> bool:
        self._scroll_pending = False
        if self._following_end:
            self.position.set_value(self.position.get_upper() - self.position.get_page_size())
        return GLib.SOURCE_REMOVE
