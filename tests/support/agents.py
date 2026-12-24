"""Handles the agent window as the user does."""

from tests.support.gtk import wait_until


def ready(agents):
    return wait_until(agents.open_button.get_sensitive)


def choose(agents, row, value):
    row.set_selected(row.values.index(value))
    assert ready(agents)
