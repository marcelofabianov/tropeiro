from dataclasses import replace

import pytest

from tropeiro.domain.agent import Agent, Origin
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.place import Place
from tropeiro.domain.profile import MAX_NAME_LENGTH, Profile, clean_name, is_same_name
from tropeiro.ui.labels import describe_profile, explain_profile, list_menu_actions

pytestmark = pytest.mark.unit

LOCAL = LaunchChoice(Agent.OPENCODE, Origin.OLLAMA, "/site", "qwen3:8b")
CLOUD = LaunchChoice(Agent.CLAUDE, Origin.ACCOUNT, "/site")


@pytest.mark.parametrize(
    ("typed", "name"),
    [
        ("  my   site ", "my site"),
        ("site\nExec=rm", "site Exec=rm"),
        ("a\x00\x1bb", "ab"),
        (" \n", ""),
        ("x" * 99, "x" * MAX_NAME_LENGTH),
    ],
)
def test_the_name_has_one_visible_line(typed, name):
    assert clean_name(typed) == name


def test_the_same_name_ignores_capital_letters():
    assert is_same_name("Ótimo Site", " ótimo  site")
    assert not is_same_name("site", "site 2")


def test_the_text_of_a_profile_is_short():
    assert describe_profile(LOCAL) == "opencode - qwen3:8b"
    assert describe_profile(CLOUD) == "Claude Code - Padrão da conta"


def test_the_details_tell_where_the_project_goes():
    assert explain_profile(LOCAL) == "Local\n/site"
    assert explain_profile(CLOUD) == "Nuvem: Anthropic\n/site"
    extra = replace(CLOUD, extra_directories=("/a", "/b"))
    assert explain_profile(extra).endswith("\n/site e mais 2 pastas")
    assert explain_profile(replace(extra, extra_directories=("/a",))).endswith("\n/site e mais 1 pasta")
    assert explain_profile(replace(CLOUD, worktree=True)).endswith("\n/site, em cópia separada")
    assert explain_profile(replace(CLOUD, place=Place.HERDR)) == "Nuvem: Anthropic · Herdr\n/site"


def test_the_menu_marks_the_cloud():
    actions = list_menu_actions([Profile(1, "a", LOCAL), Profile(2, "b", CLOUD)])
    assert actions == [(1, "a"), (2, "b (nuvem)")]
