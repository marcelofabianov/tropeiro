"""How to open an agent: the choice of the user and the command it becomes."""

import json
from dataclasses import dataclass, field

from tropeiro.domain import reasoning
from tropeiro.domain.agent import (
    Agent,
    Origin,
    Permission,
    Session,
    accepts_worktree,
    extra_directory_permissions_for,
    origins_for,
    permissions_for,
    sessions_for,
)
from tropeiro.domain.place import Place

RECOMMENDED_CONTEXT_TOKENS = 64_000  # what Ollama recommends for agents

_OPENCODE_MAIN_AGENTS = ("build", "plan")
_OPENCODE_SUBAGENTS = ("general", "explore")
# A project may bring other subagents, with rules of their own.
_OPENCODE_CALLS = {"*": "deny"} | dict.fromkeys(_OPENCODE_SUBAGENTS, "allow")
_OPENCODE_RULES = {  # "execute" runs scripts with network access, so it follows the others
    Permission.ASK: {"edit": "ask", "bash": "ask", "execute": "ask", "task": _OPENCODE_CALLS},
    Permission.READ_ONLY: {"edit": "deny", "bash": "deny", "execute": "deny", "task": _OPENCODE_CALLS},
}
_CLAUDE_MODES = {
    Permission.PLAN: "plan",
    Permission.ASK: "manual",
    Permission.ACCEPT_EDITS: "acceptEdits",
    Permission.AUTO: "auto",
}
_CLAUDE_SESSIONS = {Session.CONTINUE: ("--continue",), Session.PICK: ("--resume",)}
_CLAUDE_MODEL_ALIASES = ("FABLE", "OPUS", "SONNET", "HAIKU")
# By default the copy would start from the main branch of the remote.
_CLAUDE_WORKTREE = ("--worktree", "--settings", json.dumps({"worktree": {"baseRef": "head"}}))
_CODEX_SESSIONS = {Session.CONTINUE: ("resume", "--last"), Session.PICK: ("resume",)}
_CODEX_SANDBOX = {
    Permission.READ_ONLY: ("--sandbox", "read-only", "--ask-for-approval", "on-request"),
    Permission.WORKSPACE: ("--sandbox", "workspace-write", "--ask-for-approval", "on-request"),
    Permission.WORKSPACE_UNATTENDED: ("--sandbox", "workspace-write", "--ask-for-approval", "never"),
}


class InvalidChoiceError(ValueError):
    """The agent does not accept this combination."""


@dataclass(frozen=True)
class LaunchChoice:
    agent: Agent
    origin: Origin
    directory: str
    model: str | None = None  # None: the default of the account
    effort: str | None = None
    permission: Permission = Permission.DEFAULT
    session: Session = Session.NEW
    context_tokens: int | None = None
    extra_directories: tuple[str, ...] = ()
    worktree: bool = False  # work on a copy made by Git
    place: Place = Place.AUTOMATIC

    def __post_init__(self) -> None:
        if self.origin not in origins_for(self.agent):
            raise InvalidChoiceError(f"{self.agent} does not open with {self.origin}")
        if self.origin is Origin.OLLAMA and not self.model:
            raise InvalidChoiceError("a local model must be chosen")
        if self.permission not in permissions_for(self.agent, self.origin):
            raise InvalidChoiceError(f"{self.agent} does not accept {self.permission}")
        if self.session not in sessions_for(self.agent):
            raise InvalidChoiceError(f"{self.agent} does not accept {self.session}")
        if self.extra_directories and self.permission not in extra_directory_permissions_for(self.agent):
            raise InvalidChoiceError(f"{self.agent} does not accept other folders with {self.permission}")
        if self.worktree and not accepts_worktree(self.agent, self.session):
            raise InvalidChoiceError(f"{self.agent} does not accept a worktree with {self.session}")

    @property
    def effort_value(self) -> str | None:
        # Models that only switch reasoning on take any named effort as "on".
        return "high" if self.effort == reasoning.ON else self.effort


@dataclass(frozen=True)
class LaunchPlan:
    command: list[str]
    set_env: dict[str, str] = field(default_factory=dict)
    unset_env: tuple[str, ...] = ()


def has_enough_context(context_tokens: int | None) -> bool:
    return context_tokens is not None and context_tokens >= RECOMMENDED_CONTEXT_TOKENS


def build_plan(choice: LaunchChoice, api_url: str) -> LaunchPlan:
    builders = {Agent.OPENCODE: _plan_opencode, Agent.CLAUDE: _plan_claude, Agent.CODEX: _plan_codex}
    return builders[choice.agent](choice, api_url)


def _add_directories(choice: LaunchChoice) -> list[str]:
    return [item for directory in choice.extra_directories for item in ("--add-dir", directory)]


def _plan_opencode(choice: LaunchChoice, api_url: str) -> LaunchPlan:
    # The background server of opencode would not see the settings of this launch.
    command = ["opencode", "--standalone"]
    if choice.permission is Permission.APPROVE_ALL:
        command.append("--auto")
    if choice.session is Session.CONTINUE:
        command.append("--continue")
    env = {
        "OPENCODE_CONFIG_CONTENT": json.dumps(_opencode_config(choice, api_url)),
        "OPENCODE_DISABLE_FREE_MODELS": "1",  # the free models of opencode run in the cloud
    }
    return LaunchPlan(command, env)


def _opencode_config(choice: LaunchChoice, api_url: str) -> dict:
    # Without ":latest" the name matches opencode.json and keeps the limits set there.
    model = choice.model.removesuffix(":latest")
    options = {"reasoningEffort": choice.effort_value} if choice.effort_value else {}
    config = {
        "model": f"ollama/{model}",
        "provider": {
            "ollama": {
                "npm": "@ai-sdk/openai-compatible",
                "options": {"baseURL": f"{api_url}/v1"},
                "models": {model: {"options": options}},
            }
        },
        # While starting, opencode may swap the default model for another one it loaded first,
        # even from the cloud. Pinning the agents and allowing only Ollama prevents that.
        "agent": {name: {"model": f"ollama/{model}"} for name in _OPENCODE_MAIN_AGENTS},
        "enabled_providers": ["ollama"],
    }
    if choice.permission in _OPENCODE_RULES:
        _restrict_opencode(config, choice.permission)
    return config


def _restrict_opencode(config: dict, permission: Permission) -> None:
    """The rules of each agent win over the general ones, and the project may bring its own."""
    rules = _OPENCODE_RULES[permission]
    config["permission"] = rules
    config["default_agent"] = _OPENCODE_MAIN_AGENTS[0]
    for name in (*_OPENCODE_MAIN_AGENTS, *_OPENCODE_SUBAGENTS):
        config["agent"].setdefault(name, {})["permission"] = rules
    # It only searches: asking would give it tools that it does not have.
    config["agent"]["explore"]["permission"] = _OPENCODE_RULES[Permission.READ_ONLY]


def _plan_claude(choice: LaunchChoice, api_url: str) -> LaunchPlan:
    command = ["claude", *(_CLAUDE_WORKTREE if choice.worktree else ())]
    if choice.model:
        command += ["--model", choice.model]
    if choice.effort_value in reasoning.CLAUDE_EFFORTS:
        command += ["--effort", choice.effort_value]
    if choice.permission in _CLAUDE_MODES:
        command += ["--permission-mode", _CLAUDE_MODES[choice.permission]]
    command += _CLAUDE_SESSIONS.get(choice.session, ())
    command += _add_directories(choice)
    if choice.origin is Origin.ACCOUNT:
        return LaunchPlan(command)
    # These would send the conversation to another service.
    unset = ("CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY")
    return LaunchPlan(command, _claude_local_env(choice, api_url), unset)


def _claude_local_env(choice: LaunchChoice, api_url: str) -> dict[str, str]:
    env = {
        "ANTHROPIC_BASE_URL": api_url,
        "ANTHROPIC_AUTH_TOKEN": "ollama",  # required by Claude Code, ignored by Ollama
        "ANTHROPIC_API_KEY": "",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_SUBAGENT_MODEL": choice.model,
        "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
    }
    # Internal tasks ask for these aliases and must use the chosen model too.
    env |= {f"ANTHROPIC_DEFAULT_{alias}_MODEL": choice.model for alias in _CLAUDE_MODEL_ALIASES}
    if choice.context_tokens:
        # Otherwise Claude Code assumes 1 million tokens for a model it does not know.
        env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] = str(choice.context_tokens)
    if choice.effort == reasoning.OFF:
        env["MAX_THINKING_TOKENS"] = "0"
    return env


def _plan_codex(choice: LaunchChoice, api_url: str) -> LaunchPlan:
    command = ["codex", *_CODEX_SESSIONS.get(choice.session, ())]
    if choice.worktree:
        command.append("--worktree")
    env = {}
    if choice.origin is Origin.OLLAMA:
        # The background server of Codex would not see the options of this launch.
        command += ["--oss", "--local-provider", "ollama", "--no-daemon"]
        env["CODEX_OSS_BASE_URL"] = f"{api_url}/v1"
        if choice.context_tokens:
            command += ["-c", f"model_context_window={choice.context_tokens}"]
    if choice.model:
        command += ["--model", choice.model]
    if choice.effort_value:
        command += ["-c", f'model_reasoning_effort="{choice.effort_value}"']
    command += _CODEX_SANDBOX.get(choice.permission, ())
    command += _add_directories(choice)
    return LaunchPlan(command, env)
