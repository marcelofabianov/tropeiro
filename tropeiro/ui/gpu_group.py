"""Usage of the GPU."""

from gi.repository import Adw, Gtk

from tropeiro.infrastructure.gpu import GpuUsage
from tropeiro.ui.formatting import format_size

_BAR_WIDTH = 120
_FULL_PERCENT = 100


class UsageRow(Adw.ActionRow):
    def __init__(self, title: str) -> None:
        super().__init__(title=title)
        self.bar = Gtk.ProgressBar(valign=Gtk.Align.CENTER, width_request=_BAR_WIDTH)
        self.add_suffix(self.bar)

    def show_usage(self, text: str, fraction: float) -> None:
        self.set_subtitle(text)
        self.bar.set_fraction(min(fraction, 1))


class GpuGroup(Adw.PreferencesGroup):
    """Hides what the GPU does not report."""

    def __init__(self) -> None:
        super().__init__(title="GPU")
        self.load = UsageRow("Carga")
        self.memory = UsageRow("Memória")
        self.add(self.load)
        self.add(self.memory)

    def show_usage(self, usage: GpuUsage) -> None:
        has_load = usage.load_percent is not None
        has_memory = usage.used_bytes is not None and bool(usage.total_bytes)
        self.load.set_visible(has_load)
        self.memory.set_visible(has_memory)
        self.set_visible(has_load or has_memory)
        if has_load:
            self.load.show_usage(f"{usage.load_percent}%", usage.load_percent / _FULL_PERCENT)
        if has_memory:
            text = f"{format_size(usage.used_bytes)} de {format_size(usage.total_bytes)}"
            self.memory.show_usage(text, usage.used_bytes / usage.total_bytes)
