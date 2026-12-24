"""Texts of the screen for each value of the domain."""

from tropeiro.domain import reasoning
from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice, has_enough_context
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.agent_launcher import TERMINALS, LaunchFailure

_TOKENS_PER_THOUSAND = 1000

SERVICE_STATES = {  # (title, description)
    ServiceState.ACTIVE: ("Em execução", "O Ollama está ligado."),
    ServiceState.INACTIVE: ("Parado", "O Ollama está desligado."),
    ServiceState.FAILED: ("Falhou", "O serviço parou por causa de um erro."),
    ServiceState.ACTIVATING: ("Iniciando…", "Aguarde um instante."),
    ServiceState.RESTARTING: ("Reiniciando…", "Aguarde um instante."),
    ServiceState.DEACTIVATING: ("Parando…", "Aguarde um instante."),
    ServiceState.UNKNOWN: ("Estado desconhecido", "Não foi possível consultar o serviço."),
}
AGENTS = {Agent.OPENCODE: "opencode", Agent.CLAUDE: "Claude Code", Agent.CODEX: "Codex"}
COMPANIES = {Agent.CLAUDE: "Anthropic", Agent.CODEX: "OpenAI"}
ACCOUNT_DEFAULT_MODEL = "Padrão da conta"
EFFORTS = {
    None: "Padrão do modelo",
    reasoning.OFF: "Sem raciocínio",
    reasoning.ON: "Com raciocínio",
    "minimal": "Mínimo",
    "low": "Baixo",
    "medium": "Médio",
    "high": "Alto",
    "xhigh": "Muito alto",
    "max": "Máximo",
    "ultra": "Ultra",
    "persistent": "Persistente",
}

CAPABILITIES = {
    "tools": "ferramentas",
    "thinking": "raciocínio",
    "vision": "imagens",
    "embedding": "busca (embedding)",
    "audio": "áudio",
    "cloud": "nuvem",
}
_INPUTS = {"Text": "Texto", "Image": "Imagem", "Audio": "Áudio", "Video": "Vídeo"}

_DEFAULT_PERMISSION = ("Padrão", "Segue a configuração do próprio programa.")
_ASK = ("Perguntar antes", "Pede aprovação para editar arquivos e executar comandos.")
_PERMISSIONS = {  # (name, explanation)
    Agent.OPENCODE: {
        Permission.DEFAULT: ("Padrão", "Segue o seu opencode.json. Sem regras lá, não pergunta."),
        Permission.ASK: _ASK,
        Permission.READ_ONLY: (
            "Somente leitura",
            "Lê e pesquisa, mas não edita arquivos nem executa comandos.",
        ),
        Permission.APPROVE_ALL: ("Aprovar tudo", "Nunca pergunta. Só respeita o que estiver negado."),
    },
    Agent.CLAUDE: {
        Permission.DEFAULT: _DEFAULT_PERMISSION,
        Permission.PLAN: (
            "Planejar",
            "Estuda o projeto e propõe um plano antes de alterar qualquer coisa.",
        ),
        Permission.ASK: _ASK,
        Permission.ACCEPT_EDITS: (
            "Aceitar edições",
            "Edita arquivos sem perguntar e pede aprovação para comandos.",
        ),
        Permission.AUTO: ("Automático", "Um classificador decide o que pode seguir sem perguntar."),
    },
    Agent.CODEX: {
        Permission.DEFAULT: _DEFAULT_PERMISSION,
        Permission.READ_ONLY: ("Somente leitura", "Lê o projeto. Para alterar algo, precisa pedir."),
        Permission.WORKSPACE: ("Gravar na pasta", "Edita só dentro da pasta e pede para sair dela."),
        Permission.WORKSPACE_UNATTENDED: (
            "Gravar sem perguntar",
            "Edita só dentro da pasta e nunca pergunta.",
        ),
    },
}
_SESSIONS = {
    Session.NEW: ("Nova", "Começa uma conversa do zero."),
    Session.CONTINUE: ("Continuar a última", "Retoma a conversa mais recente."),
    Session.PICK: ("Escolher na lista", "Mostra as conversas anteriores no terminal."),
}
_OPENCODE_CONTINUE = ("Continuar a última", "Retoma a conversa, com o modelo que ela já usava.")


def describe_permission(agent: Agent, permission: Permission) -> tuple[str, str]:
    return _PERMISSIONS[agent][permission]


def describe_session(agent: Agent, session: Session) -> tuple[str, str]:
    if agent is Agent.OPENCODE and session is Session.CONTINUE:
        return _OPENCODE_CONTINUE
    return _SESSIONS[session]


def name_origin(agent: Agent, origin: Origin) -> str:
    return "Do Ollama (local)" if origin is Origin.OLLAMA else f"Da conta, na {COMPANIES[agent]}"


def name_effort(effort: str | None) -> str:
    return EFFORTS.get(effort, effort)


def translate_inputs(inputs: str) -> str:
    return ", ".join(_INPUTS.get(item, item) for item in inputs.split(", "))


def describe_destination(agent: Agent, origin: Origin, context_tokens: int | None) -> str:
    """Where the content of the project goes, and whether the context is small."""
    if origin is Origin.ACCOUNT:
        return f"Nuvem: o conteúdo do projeto é enviado à {COMPANIES[agent]}, pela sua conta."
    local = "Local: a conversa fica no seu computador."
    if has_enough_context(context_tokens):
        return local
    size = "não define o contexto"
    if context_tokens:
        size = f"tem {context_tokens // _TOKENS_PER_THOUSAND} mil tokens de contexto"
    return f"{local} Este modelo {size}; para agentes, o recomendado é 64 mil ou mais."


def describe_failure(failure: LaunchFailure, choice: LaunchChoice) -> str:
    return {
        LaunchFailure.AGENT_MISSING: f"{AGENTS[choice.agent]} não foi encontrado.",
        LaunchFailure.DIRECTORY_MISSING: f"A pasta não existe mais: {choice.directory}",
        LaunchFailure.TERMINAL_MISSING: f"Nenhum terminal encontrado ({', '.join(TERMINALS)}).",
        LaunchFailure.TERMINAL_FAILED: "Não foi possível abrir o terminal.",
    }[failure]
