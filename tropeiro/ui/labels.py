"""Texts of the screen for each value of the domain."""

from collections.abc import Iterable, Sequence

from tropeiro.domain import reasoning
from tropeiro.domain.agent import (
    Agent,
    Origin,
    Permission,
    Session,
    extra_directory_permissions_for,
)
from tropeiro.domain.fitness import BestFit, Fitness, Hardware
from tropeiro.domain.launch import LaunchChoice, has_enough_context
from tropeiro.domain.place import Place
from tropeiro.domain.profile import Profile
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.agent_launcher import LaunchFailure
from tropeiro.ui.formatting import format_size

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
PLACES = {
    Place.AUTOMATIC: "Automático",
    Place.TILIX: "Tilix",
    Place.GHOSTTY: "Ghostty",
    Place.PTYXIS: "Ptyxis",
    Place.HERDR: "Herdr",
    Place.ORCA: "Orca",
}
_TERMINALS = "Tilix, Ghostty ou Ptyxis"
_PLACE_EXPLANATIONS = {
    Place.AUTOMATIC: f"O primeiro terminal encontrado: {_TERMINALS}.",
    Place.HERDR: "Em uma aba nova, na pasta. Se ele estiver fechado, abre antes em um terminal.",
    Place.ORCA: "Se a pasta ainda não estiver no Orca, ela entra na lista de projetos dele.",
}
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
FITNESS = {
    Fitness.COMFORTABLE: "folgado",
    Fitness.GOOD: "cabe na GPU",
    Fitness.REASONABLE: "maior parte na GPU",
    Fitness.SLOW: "lento",
    Fitness.AT_THE_LIMIT: "no limite",
    Fitness.DOES_NOT_RUN: "não roda",
}
_UNKNOWN = "—"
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
        Permission.WORKSPACE: (
            "Gravar na pasta",
            "Edita só dentro das pastas escolhidas e pede para sair delas.",
        ),
        Permission.WORKSPACE_UNATTENDED: (
            "Gravar sem perguntar",
            "Edita só dentro das pastas escolhidas e nunca pergunta.",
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


def describe_extra_directories(agent: Agent, permission: Permission) -> str:
    accepted = extra_directory_permissions_for(agent)
    if permission in accepted:
        return "O agente também usa estas pastas, com as mesmas permissões."
    names = " ou ".join(f"“{describe_permission(agent, item)[0]}”" for item in accepted)
    return f"Só com a permissão {names}."


def name_place(place: Place, installed: bool) -> str:
    return PLACES[place] if installed else f"{PLACES[place]} (não encontrado)"


def describe_place(place: Place) -> str:
    return _PLACE_EXPLANATIONS.get(place, "Em uma janela do terminal.")


def describe_worktree(agent: Agent, session: Session, in_git: bool) -> str:
    if not in_git:
        return "Só em uma pasta com Git."
    if session is not Session.NEW:
        return "Só em uma conversa nova."
    end = (
        "Se houver mudanças, ele pergunta ao sair se a mantém."
        if agent is Agent.CLAUDE
        else "Ela não é apagada ao sair."
    )
    return f"O agente trabalha em outra pasta, a partir do último commit. {end}"


def describe_session(agent: Agent, session: Session) -> tuple[str, str]:
    if agent is Agent.OPENCODE and session is Session.CONTINUE:
        return _OPENCODE_CONTINUE
    return _SESSIONS[session]


def name_origin(agent: Agent, origin: Origin) -> str:
    return "Do Ollama (local)" if origin is Origin.OLLAMA else f"Da conta, na {COMPANIES[agent]}"


def name_effort(effort: str | None) -> str:
    return EFFORTS.get(effort, effort)


def describe_profile(choice: LaunchChoice) -> str:
    return f"{AGENTS[choice.agent]} - {choice.model or ACCOUNT_DEFAULT_MODEL}"


def explain_profile(choice: LaunchChoice) -> str:
    """What does not fit in the list."""
    local = choice.origin is Origin.OLLAMA
    destination = "Local" if local else f"Nuvem: {COMPANIES[choice.agent]}"
    place = "" if choice.place is Place.AUTOMATIC else f" · {PLACES[choice.place]}"
    return f"{destination}{place}\n{choice.directory}{_describe_folders(choice)}"


def describe_cloud(agent: Agent) -> str:
    return f"Nuvem: o conteúdo do projeto é enviado à {COMPANIES[agent]}"


def _describe_folders(choice: LaunchChoice) -> str:
    count = len(choice.extra_directories)
    extra = f" e mais {count} {'pasta' if count == 1 else 'pastas'}" if count else ""
    return f"{extra}, em cópia separada" if choice.worktree else extra


def list_menu_actions(profiles: Sequence[Profile]) -> list[tuple[int, str]]:
    """In the menu there is no window to warn that the project goes to the cloud."""
    return [
        (profile.id, f"{profile.name} (nuvem)" if profile.choice.origin is Origin.ACCOUNT else profile.name)
        for profile in profiles
    ]


def describe_fitness(fitness: Fitness) -> str:
    return f"{fitness.value} · {FITNESS[fitness]}"


def describe_best_fit(fit: BestFit | None, several_sizes: bool) -> str:
    if fit is None:
        return _UNKNOWN
    if fit.fitness is Fitness.DOES_NOT_RUN:
        return describe_fitness(fit.fitness)
    return f"{fit.fitness.value} · {'até ' if several_sizes else ''}{fit.parameter_size}"


def explain_fitness(hardware: Hardware | None) -> str:
    if hardware is None:
        return "Sem nota: não foi possível ler a memória do computador."
    gpu = f"GPU de {format_size(hardware.vram_bytes)}" if hardware.vram_bytes else "sem GPU compatível"
    grades = ", ".join(f"{fitness.value} {name}" for fitness, name in FITNESS.items())
    return f"Nota estimada para {gpu} e {format_size(hardware.ram_bytes)} de memória: {grades}."


def describe_capabilities(capabilities: Iterable[str]) -> str:
    return ", ".join(CAPABILITIES.get(item, item) for item in capabilities)


def translate_inputs(inputs: str) -> str:
    return ", ".join(_INPUTS.get(item, item) for item in inputs.split(", "))


def describe_destination(
    agent: Agent, origin: Origin, context_tokens: int | None, has_extra_directories: bool = False
) -> str:
    """Where the content of the project goes, and whether the context is small."""
    if origin is Origin.ACCOUNT:
        content = "do projeto e das pastas adicionais" if has_extra_directories else "do projeto"
        return f"Nuvem: o conteúdo {content} é enviado à {COMPANIES[agent]}, pela sua conta."
    local = "Local: a conversa fica no seu computador."
    if has_enough_context(context_tokens):
        return local
    size = "não define o contexto"
    if context_tokens:
        size = f"tem {context_tokens // _TOKENS_PER_THOUSAND} mil tokens de contexto"
    return f"{local} Este modelo {size}; para agentes, o recomendado é 64 mil ou mais."


def describe_failure(failure: LaunchFailure, choice: LaunchChoice) -> str:
    place = "O terminal" if choice.place is Place.AUTOMATIC else PLACES[choice.place]
    return {
        LaunchFailure.AGENT_MISSING: f"{AGENTS[choice.agent]} não foi encontrado.",
        LaunchFailure.DIRECTORY_MISSING: f"A pasta não existe mais: {choice.directory}",
        LaunchFailure.EXTRA_DIRECTORY_MISSING: "Uma das pastas adicionais não existe mais.",
        LaunchFailure.GIT_MISSING: f"A cópia separada precisa de uma pasta com Git: {choice.directory}",
        LaunchFailure.TERMINAL_MISSING: f"Nenhum terminal encontrado ({_TERMINALS}).",
        LaunchFailure.PLACE_MISSING: f"{place} não foi encontrado. Escolha outro em “Abrir em”.",
        LaunchFailure.PLACE_FAILED: f"{place} não respondeu. Confira se ele abre e tente de novo.",
    }[failure]
