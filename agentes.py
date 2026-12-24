"""Agentes de código que o Ollama Monitor abre no terminal: opções e comando de cada um."""

import json
import os
import re
import shutil
from pathlib import Path

NOMES = {"opencode": "opencode", "claude": "Claude Code", "codex": "Codex"}
# Quem recebe o conteúdo do projeto quando o modelo é o da conta. O opencode só abre com o Ollama.
EMPRESAS = {"claude": "Anthropic", "codex": "OpenAI"}
CONTEXTO_RECOMENDADO = 64_000  # recomendação do Ollama para agentes
PADRAO = ("padrao", "Padrão", "Segue a configuração do próprio programa.")

# Listas de (valor salvo, nome, explicação). O primeiro item é o inicial.
PERMISSOES = {
    "opencode": [
        ("padrao", "Padrão", "Segue o seu opencode.json. Sem regras lá, não pergunta."),
        ("perguntar", "Perguntar antes", "Pede aprovação para editar arquivos e executar comandos."),
        ("leitura", "Somente leitura", "Lê e pesquisa, mas não edita arquivos nem executa comandos."),
        ("tudo", "Aprovar tudo", "Nunca pergunta. Só respeita o que estiver negado."),
    ],
    "claude": [
        PADRAO,
        ("plan", "Planejar", "Estuda o projeto e propõe um plano antes de alterar qualquer coisa."),
        ("manual", "Perguntar antes", "Pede aprovação para editar arquivos e executar comandos."),
        ("acceptEdits", "Aceitar edições", "Edita arquivos sem perguntar e pede aprovação para comandos."),
        ("auto", "Automático", "Um classificador decide o que pode seguir sem perguntar."),
    ],
    "codex": [
        PADRAO,
        ("leitura", "Somente leitura", "Lê o projeto. Para alterar algo, precisa pedir."),
        ("pasta", "Gravar na pasta", "Edita só dentro da pasta e pede para sair dela."),
        ("pasta-direto", "Gravar sem perguntar", "Edita só dentro da pasta e nunca pergunta."),
    ],
}
REGRAS_OPENCODE = {  # "execute" roda scripts com acesso à rede; por isso acompanha os outros
    "perguntar": {"edit": "ask", "bash": "ask", "execute": "ask"},
    "leitura": {"edit": "deny", "bash": "deny", "execute": "deny"},
}
SANDBOX_CODEX = {
    "leitura": ["--sandbox", "read-only", "--ask-for-approval", "on-request"],
    "pasta": ["--sandbox", "workspace-write", "--ask-for-approval", "on-request"],
    "pasta-direto": ["--sandbox", "workspace-write", "--ask-for-approval", "never"],
}

NOVA = ("nova", "Nova", "Começa uma conversa do zero.")
CONTINUAR = ("continuar", "Continuar a última", "Retoma a conversa mais recente.")
ESCOLHER = ("escolher", "Escolher na lista", "Mostra as conversas anteriores no terminal.")
SESSOES = {
    "opencode": [NOVA, ("continuar", "Continuar a última", "Retoma a conversa, com o modelo que ela já usava.")],
    "claude": [NOVA, CONTINUAR, ESCOLHER],
    "codex": [NOVA, CONTINUAR, ESCOLHER],
}

ESFORCOS = {
    "minimal": "Mínimo",
    "low": "Baixo",
    "medium": "Médio",
    "high": "Alto",
    "xhigh": "Muito alto",
    "max": "Máximo",
    "ultra": "Ultra",
    "persistent": "Persistente",
}
ESFORCOS_CLAUDE = ["low", "medium", "high", "xhigh", "max"]
MODELO_PADRAO = ("Padrão da conta", None)


def completar_path():
    """Aberto pelo menu do GNOME, o PATH não inclui as pastas onde estes programas se instalam."""
    casa = Path.home()
    node = sorted(
        casa.glob(".nvm/versions/node/v*/bin"),
        key=lambda pasta: [int(n) for n in re.findall(r"\d+", pasta.parent.name)],
        reverse=True,
    )
    extras = [casa / ".local/bin", casa / ".opencode/bin", *node, casa / ".bun/bin"]
    atuais = os.environ.get("PATH", os.defpath).split(os.pathsep)
    novas = [str(pasta) for pasta in extras if pasta.is_dir() and str(pasta) not in atuais]
    os.environ["PATH"] = os.pathsep.join(atuais + novas)


def instalados():
    return [agente for agente in NOMES if shutil.which(agente)]


def listar_permissoes(agente, origem):
    # O classificador do modo automático precisa de um modelo Claude.
    return [p for p in PERMISSOES[agente] if not (p[0] == "auto" and origem == "ollama")]


def nomear_niveis(valores):
    return [("Padrão do modelo", None)] + [(ESFORCOS.get(valor, valor), valor) for valor in valores]


def niveis_do_ollama(detalhes, agente):
    """Níveis de raciocínio que o modelo aceita: lista de (nome na tela, valor)."""
    if "thinking" not in (detalhes.get("capabilities") or []):
        return nomear_niveis([])
    valores = (detalhes.get("thinking") or {}).get("values") or [False, "low", "medium", "high"]
    com_nome = [valor for valor in valores if isinstance(valor, str)]
    if agente == "claude":
        com_nome = [valor for valor in com_nome if valor in ESFORCOS_CLAUDE]
    niveis = nomear_niveis(com_nome)
    if not com_nome and True in valores:
        niveis.append(("Com raciocínio", "high"))  # só liga e desliga: qualquer nível liga
    if False in valores:
        niveis.insert(1, ("Sem raciocínio", "none"))
    return niveis


def contexto_do_ollama(detalhes):
    """Tamanho do contexto que o modelo define, em tokens, ou None."""
    achado = re.search(r"^num_ctx\s+(\d+)", detalhes.get("parameters") or "", re.MULTILINE)
    return int(achado[1]) if achado else None


def modelos_da_conta_claude():
    """Lista de (nome, valor, níveis). Os apelidos apontam sempre para a versão mais recente."""
    niveis = nomear_niveis(ESFORCOS_CLAUDE)
    apelidos = [("Fable", "fable"), ("Opus", "opus"), ("Sonnet", "sonnet"), ("Haiku", "haiku")]
    return [(nome, valor, niveis) for nome, valor in [MODELO_PADRAO, *apelidos]]


def modelos_da_conta_codex(saida):
    """O mesmo, a partir da saída de "codex debug models"."""
    try:
        catalogo = json.loads(saida)["models"]
        modelos = [
            (
                modelo.get("display_name") or modelo["slug"],
                modelo["slug"],
                nomear_niveis([n["effort"] for n in modelo.get("supported_reasoning_levels") or []]),
            )
            for modelo in catalogo
            if modelo.get("visibility") == "list"
        ]
    except (ValueError, KeyError, TypeError):
        modelos = []
    return [(*MODELO_PADRAO, nomear_niveis(["low", "medium", "high"])), *modelos]


def avisar_destino(agente, origem, contexto=None):
    """Texto que diz para onde vai o conteúdo do projeto e se o contexto é pequeno."""
    if origem == "conta":
        return f"Nuvem: o conteúdo do projeto é enviado à {EMPRESAS[agente]}, pela sua conta."
    if contexto and contexto >= CONTEXTO_RECOMENDADO:
        return "Local: a conversa fica no seu computador."
    tamanho = f"tem {contexto // 1000} mil tokens de contexto" if contexto else "não define o contexto"
    return (
        f"Local: a conversa fica no seu computador. Este modelo {tamanho}; "
        "para agentes, o recomendado é 64 mil ou mais."
    )


def montar(escolhas, api):
    """Comando e variáveis de ambiente para abrir o agente. Variável com None deve ser removida."""
    agente = escolhas["agente"]
    montadores = {"opencode": montar_opencode, "claude": montar_claude, "codex": montar_codex}
    return montadores[agente](escolhas, api)


def montar_opencode(escolhas, api):
    # Sem ":latest", o nome coincide com o do opencode.json e mantém os limites definidos lá.
    modelo = escolhas["modelo"].removesuffix(":latest")
    opcoes = {"reasoningEffort": escolhas["nivel"]} if escolhas.get("nivel") else {}
    configuracao = {
        "model": f"ollama/{modelo}",
        "provider": {
            "ollama": {
                "npm": "@ai-sdk/openai-compatible",
                "options": {"baseURL": f"{api}/v1"},
                "models": {modelo: {"options": opcoes}},
            }
        },
        # Ao abrir, o opencode pode trocar o modelo padrão por outro que carregou antes, até da
        # nuvem. Fixar o modelo nos agentes e só aceitar o Ollama evita isso.
        "agent": {nome: {"model": f"ollama/{modelo}"} for nome in ("build", "plan")},
        "enabled_providers": ["ollama"],
    }
    permissao = escolhas.get("permissao")
    if permissao in REGRAS_OPENCODE:
        configuracao["permission"] = REGRAS_OPENCODE[permissao]
    # O servidor em segundo plano do opencode não veria a configuração desta abertura.
    comando = ["opencode", "--standalone"]
    if permissao == "tudo":
        comando.append("--auto")
    if escolhas.get("sessao") == "continuar":
        comando.append("--continue")
    return comando, {
        "OPENCODE_CONFIG_CONTENT": json.dumps(configuracao),
        "OPENCODE_DISABLE_FREE_MODELS": "1",  # modelos gratuitos do opencode, que rodam na nuvem
    }


def montar_claude(escolhas, api):
    comando, ambiente = ["claude"], {}
    modelo, nivel = escolhas.get("modelo"), escolhas.get("nivel")
    if modelo:
        comando += ["--model", modelo]
    if nivel in ESFORCOS_CLAUDE:
        comando += ["--effort", nivel]
    if escolhas.get("permissao", "padrao") != "padrao":
        comando += ["--permission-mode", escolhas["permissao"]]
    comando += {"continuar": ["--continue"], "escolher": ["--resume"]}.get(escolhas.get("sessao"), [])
    if escolhas["origem"] == "ollama":
        ambiente = {
            "ANTHROPIC_BASE_URL": api,
            "ANTHROPIC_AUTH_TOKEN": "ollama",  # exigido pelo Claude Code e ignorado pelo Ollama
            "ANTHROPIC_API_KEY": "",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            # Tarefas internas e subagentes também usam o modelo escolhido.
            **{f"ANTHROPIC_DEFAULT_{n}_MODEL": modelo for n in ("FABLE", "OPUS", "SONNET", "HAIKU")},
            "CLAUDE_CODE_SUBAGENT_MODEL": modelo,
            "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
            # Estas levariam a conversa a outro serviço.
            "CLAUDE_CODE_USE_BEDROCK": None,
            "CLAUDE_CODE_USE_VERTEX": None,
            "CLAUDE_CODE_USE_FOUNDRY": None,
        }
        if escolhas.get("contexto"):
            # Sem isto, o Claude Code supõe 1 milhão de tokens para modelos que não conhece.
            ambiente["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] = str(escolhas["contexto"])
        if nivel == "none":
            ambiente["MAX_THINKING_TOKENS"] = "0"
    return comando, ambiente


def montar_codex(escolhas, api):
    comando = ["codex"]
    comando += {"continuar": ["resume", "--last"], "escolher": ["resume"]}.get(escolhas.get("sessao"), [])
    ambiente = {}
    if escolhas["origem"] == "ollama":
        # O servidor em segundo plano do Codex não veria as opções desta abertura.
        comando += ["--oss", "--local-provider", "ollama", "--no-daemon"]
        ambiente["CODEX_OSS_BASE_URL"] = f"{api}/v1"
        if escolhas.get("contexto"):
            comando += ["-c", f"model_context_window={escolhas['contexto']}"]
    if escolhas.get("modelo"):
        comando += ["--model", escolhas["modelo"]]
    if escolhas.get("nivel"):
        comando += ["-c", f'model_reasoning_effort="{escolhas["nivel"]}"']
    comando += SANDBOX_CODEX.get(escolhas.get("permissao"), [])
    return comando, ambiente
