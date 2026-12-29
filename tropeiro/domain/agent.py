"""Coding agents and what each one lets the user choose."""

from enum import StrEnum


class Agent(StrEnum):
    """The value is also the name of the program."""

    OPENCODE = "opencode"
    CLAUDE = "claude"
    CODEX = "codex"


class Origin(StrEnum):
    OLLAMA = "ollama"
    ACCOUNT = "account"  # the project content goes to the company behind the agent


class Session(StrEnum):
    NEW = "new"
    CONTINUE = "continue"
    PICK = "pick"


class Permission(StrEnum):
    DEFAULT = "default"
    ASK = "ask"
    READ_ONLY = "read-only"
    APPROVE_ALL = "approve-all"
    PLAN = "plan"
    ACCEPT_EDITS = "accept-edits"
    AUTO = "auto"
    WORKSPACE = "workspace"
    WORKSPACE_UNATTENDED = "workspace-unattended"


# opencode only opens with Ollama: it may fall back to a cloud model on its own.
_ORIGINS = {
    Agent.OPENCODE: (Origin.OLLAMA,),
    Agent.CLAUDE: (Origin.OLLAMA, Origin.ACCOUNT),
    Agent.CODEX: (Origin.OLLAMA, Origin.ACCOUNT),
}
_SESSIONS = {
    Agent.OPENCODE: (Session.NEW, Session.CONTINUE),
    Agent.CLAUDE: (Session.NEW, Session.CONTINUE, Session.PICK),
    Agent.CODEX: (Session.NEW, Session.CONTINUE, Session.PICK),
}
_PERMISSIONS = {
    Agent.OPENCODE: (Permission.DEFAULT, Permission.ASK, Permission.READ_ONLY, Permission.APPROVE_ALL),
    Agent.CLAUDE: (
        Permission.DEFAULT,
        Permission.PLAN,
        Permission.ASK,
        Permission.ACCEPT_EDITS,
        Permission.AUTO,
    ),
    Agent.CODEX: (
        Permission.DEFAULT,
        Permission.READ_ONLY,
        Permission.WORKSPACE,
        Permission.WORKSPACE_UNATTENDED,
    ),
}

# Codex closes with an error when it cannot write to them, which the default may lead to.
# opencode has no such option: it already reaches the other folders.
_EXTRA_DIRECTORY_PERMISSIONS = {
    Agent.OPENCODE: (),
    Agent.CLAUDE: _PERMISSIONS[Agent.CLAUDE],
    Agent.CODEX: (Permission.WORKSPACE, Permission.WORKSPACE_UNATTENDED),
}


def origins_for(agent: Agent) -> tuple[Origin, ...]:
    return _ORIGINS[agent]


def sessions_for(agent: Agent) -> tuple[Session, ...]:
    return _SESSIONS[agent]


def permissions_for(agent: Agent, origin: Origin) -> tuple[Permission, ...]:
    if origin is Origin.ACCOUNT:
        return _PERMISSIONS[agent]
    # The classifier behind the automatic mode needs a Claude model.
    return tuple(p for p in _PERMISSIONS[agent] if p is not Permission.AUTO)


def accepts_worktree(agent: Agent, session: Session) -> bool:
    """Claude Code and Codex create the copy themselves, and only for a new conversation."""
    return agent in (Agent.CLAUDE, Agent.CODEX) and session is Session.NEW


def extra_directory_permissions_for(agent: Agent) -> tuple[Permission, ...]:
    """The permissions that accept folders besides the one of the project."""
    return _EXTRA_DIRECTORY_PERMISSIONS[agent]
