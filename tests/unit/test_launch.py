import json

import pytest

from tropeiro.domain.agent import Agent, Origin, Permission, Session, permissions_for
from tropeiro.domain.launch import InvalidChoiceError, LaunchChoice, build_plan, has_enough_context

pytestmark = pytest.mark.unit

API = "http://api"
SAFE_SANDBOX = ["--sandbox", "workspace-write", "--ask-for-approval"]


def plan(agent, origin=Origin.OLLAMA, **options):
    if origin is Origin.OLLAMA:
        options.setdefault("model", "q:1")
    return build_plan(LaunchChoice(agent, origin, "/project", **options), API)


def opencode_config(**options):
    return json.loads(plan(Agent.OPENCODE, **options).set_env["OPENCODE_CONFIG_CONTENT"])


def test_opencode_receives_model_and_effort():
    config = opencode_config(model="mimo-code:latest", effort="none")
    assert config["model"] == "ollama/mimo-code"
    provider = config["provider"]["ollama"]
    assert provider["models"] == {"mimo-code": {"options": {"reasoningEffort": "none"}}}
    assert provider["options"] == {"baseURL": "http://api/v1"}


def test_opencode_cannot_fall_back_to_the_cloud():
    config = opencode_config(model="a")
    pinned = {"model": "ollama/a"}
    assert config["agent"] == {"build": pinned, "plan": pinned}
    assert config["enabled_providers"] == ["ollama"]
    assert plan(Agent.OPENCODE).set_env["OPENCODE_DISABLE_FREE_MODELS"] == "1"


@pytest.mark.parametrize(("permission", "answer"), [(Permission.ASK, "ask"), (Permission.READ_ONLY, "deny")])
def test_opencode_permission_covers_scripts_too(permission, answer):
    config = opencode_config(permission=permission)
    rules = config["permission"]
    assert {rules[name] for name in ("edit", "bash", "execute")} == {answer}
    assert rules["task"] == {"*": "deny", "general": "allow", "explore": "allow"}
    # The rules of an agent win over the general ones, and a project may bring its own.
    assert {name: agent["permission"] for name, agent in config["agent"].items()} == {
        "build": rules,
        "plan": rules,
        "general": rules,
        "explore": opencode_config(permission=Permission.READ_ONLY)["permission"],
    }
    assert config["default_agent"] == "build"


def test_opencode_default_permission_follows_the_user_file():
    config = opencode_config()
    assert "permission" not in config
    assert "default_agent" not in config
    assert not any("permission" in agent for agent in config["agent"].values())


def test_opencode_arguments():
    command = plan(Agent.OPENCODE, permission=Permission.APPROVE_ALL, session=Session.CONTINUE).command
    assert command == ["opencode", "--standalone", "--auto", "--continue"]


def test_claude_with_the_account():
    result = plan(
        Agent.CLAUDE,
        Origin.ACCOUNT,
        model="opus",
        effort="xhigh",
        permission=Permission.PLAN,
        session=Session.PICK,
    )
    options = ["--model", "opus", "--effort", "xhigh", "--permission-mode", "plan", "--resume"]
    assert result.command == ["claude", *options]
    assert not result.set_env
    assert not result.unset_env


@pytest.mark.parametrize("agent", [Agent.CLAUDE, Agent.CODEX])
def test_account_defaults_add_nothing(agent):
    assert plan(agent, Origin.ACCOUNT).command == [agent]


def test_local_claude_stays_local():
    result = plan(Agent.CLAUDE, effort="none", context_tokens=65536)
    env = result.set_env
    models = {value for name, value in env.items() if name.startswith("ANTHROPIC_DEFAULT_")}
    assert result.command == ["claude", "--model", "q:1"]
    assert env["ANTHROPIC_BASE_URL"] == API
    assert env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "65536"
    assert env["MAX_THINKING_TOKENS"] == "0"
    assert models | {env["CLAUDE_CODE_SUBAGENT_MODEL"]} == {"q:1"}
    assert {"CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX"} < set(result.unset_env)


def test_extra_directories_reach_the_agent():
    folders = {"extra_directories": ("/lib", "/my docs")}
    options = ["--add-dir", "/lib", "--add-dir", "/my docs"]
    claude = plan(Agent.CLAUDE, Origin.ACCOUNT, permission=Permission.PLAN, **folders).command
    assert claude == ["claude", "--permission-mode", "plan", *options]
    codex = plan(Agent.CODEX, Origin.ACCOUNT, permission=Permission.WORKSPACE, **folders).command
    assert codex == ["codex", *SAFE_SANDBOX, "on-request", *options]


def test_a_worktree_starts_from_the_current_commit():
    claude = plan(Agent.CLAUDE, Origin.ACCOUNT, worktree=True).command
    assert claude[:3] == ["claude", "--worktree", "--settings"]
    assert json.loads(claude[3]) == {"worktree": {"baseRef": "head"}}
    assert plan(Agent.CODEX, Origin.ACCOUNT, worktree=True).command == ["codex", "--worktree"]


def test_on_becomes_a_named_effort():
    assert plan(Agent.CLAUDE, effort="on").command[-2:] == ["--effort", "high"]
    assert plan(Agent.CODEX, effort="on").command[-1] == 'model_reasoning_effort="high"'


def test_codex_with_the_account():
    result = plan(
        Agent.CODEX,
        Origin.ACCOUNT,
        model="gpt-x",
        effort="high",
        permission=Permission.WORKSPACE,
        session=Session.CONTINUE,
    )
    options = ["--model", "gpt-x", "-c", 'model_reasoning_effort="high"', *SAFE_SANDBOX, "on-request"]
    assert result.command == ["codex", "resume", "--last", *options]
    assert not result.set_env


def test_local_codex():
    result = plan(Agent.CODEX, context_tokens=65536)
    local = ["--oss", "--local-provider", "ollama", "--no-daemon"]
    assert result.command == ["codex", *local, "-c", "model_context_window=65536", "--model", "q:1"]
    assert result.set_env == {"CODEX_OSS_BASE_URL": "http://api/v1"}


def test_automatic_mode_needs_a_claude_model():
    assert Permission.AUTO not in permissions_for(Agent.CLAUDE, Origin.OLLAMA)
    assert Permission.AUTO in permissions_for(Agent.CLAUDE, Origin.ACCOUNT)


@pytest.mark.parametrize(
    ("agent", "origin", "options"),
    [
        (Agent.OPENCODE, Origin.ACCOUNT, {}),
        (Agent.CLAUDE, Origin.OLLAMA, {"model": None}),
        (Agent.CLAUDE, Origin.OLLAMA, {"permission": Permission.AUTO}),
        (Agent.CODEX, Origin.ACCOUNT, {"permission": Permission.PLAN}),
        (Agent.OPENCODE, Origin.OLLAMA, {"session": Session.PICK}),
        (Agent.OPENCODE, Origin.OLLAMA, {"extra_directories": ("/lib",)}),
        (Agent.OPENCODE, Origin.OLLAMA, {"worktree": True}),
        (Agent.CLAUDE, Origin.ACCOUNT, {"worktree": True, "session": Session.CONTINUE}),
        (Agent.CODEX, Origin.ACCOUNT, {"worktree": True, "session": Session.PICK}),
        # Codex closes with an error when it cannot write to them.
        (Agent.CODEX, Origin.ACCOUNT, {"extra_directories": ("/lib",)}),
        (
            Agent.CODEX,
            Origin.ACCOUNT,
            {"extra_directories": ("/lib",), "permission": Permission.READ_ONLY},
        ),
    ],
)
def test_invalid_choices_do_not_exist(agent, origin, options):
    with pytest.raises(InvalidChoiceError):
        plan(agent, origin, **options)


@pytest.mark.parametrize(("tokens", "enough"), [(None, False), (63_999, False), (64_000, True)])
def test_recommended_context(tokens, enough):
    assert has_enough_context(tokens) is enough
