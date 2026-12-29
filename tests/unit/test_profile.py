from dataclasses import replace

import pytest

from tropeiro.domain.agent import Agent, Origin
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.profile import MAX_NAME_LENGTH, Profile, clean_name, is_same_name
from tropeiro.ui.labels import describe_profile, list_menu_actions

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


def test_texts_tell_where_the_project_goes():
    assert describe_profile(LOCAL) == "opencode · qwen3:8b · Local\n/site"
    assert describe_profile(CLOUD) == "Claude Code · Padrão da conta · Nuvem: Anthropic\n/site"
    extra = replace(CLOUD, extra_directories=("/a", "/b"))
    assert describe_profile(extra).endswith("\n/site e mais 2 pastas")
    assert describe_profile(replace(extra, extra_directories=("/a",))).endswith("\n/site e mais 1 pasta")
    assert describe_profile(replace(CLOUD, worktree=True)).endswith("\n/site, em cópia separada")
    actions = list_menu_actions([Profile(1, "a", LOCAL), Profile(2, "b", CLOUD)])
    assert actions == [(1, "a"), (2, "b (nuvem)")]
