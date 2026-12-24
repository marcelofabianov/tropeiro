"""Log window."""

import pytest

from tests.support.gtk import find_window, let_pass, wait_until
from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.ui.log_window import LogWindow

pytestmark = pytest.mark.integration


def text_of(window):
    return window.text.get_buffer().get_property("text")


def at_the_end(position):
    has_scroll = position.get_upper() > position.get_page_size() + 100
    return has_scroll and position.get_value() + position.get_page_size() >= position.get_upper() - 2


def test_shows_the_log_of_the_service(running_window):
    running_window.log_row.emit("activated")
    window = find_window(LogWindow)
    assert wait_until(lambda: "test line" in text_of(window))
    window.close()


def test_error_is_shown(window):
    log = LogWindow(window, ServiceJournal("x", ("sh", "-c", "echo denied >&2; exit 1")))
    assert wait_until(lambda: "Não foi possível ler os logs: denied" in text_of(log))
    log.close()


def test_opens_at_the_end_and_respects_the_user(window):
    log = LogWindow(window, ServiceJournal("x", ("sh", "-c", "seq 1 5000")))
    log.present()
    assert wait_until(lambda: at_the_end(log.position))
    let_pass(0.8)
    assert at_the_end(log.position)
    log.position.set_value(100)
    let_pass(0.5)
    assert log.position.get_value() == pytest.approx(100, abs=2)
    log.reload_button.emit("clicked")
    assert wait_until(lambda: at_the_end(log.position))
    log.close()
