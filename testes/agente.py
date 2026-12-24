"""Janela "Abrir agente": escolhas, comando de cada agente e terminal, com programas falsos."""

from comum import *

montar = agentes.montar


def valores(niveis):
    return [valor for _, valor in niveis]


# Níveis e contexto
ligado = DETALHES["mimo-code:latest"]
ver("níveis: liga e desliga", valores(agentes.niveis_do_ollama(ligado, "opencode")) == [None, "none", "high"])
ver(
    "níveis: com nome",
    valores(agentes.niveis_do_ollama(DETALHES["x<b>&y"], "codex")) == [None, "low", "high", "max"],
)
ver("níveis: sem raciocínio", valores(agentes.niveis_do_ollama(DETALHES["pequeno:1b"], "claude")) == [None])
antigo = {"capabilities": ["thinking"]}
ver(
    "níveis: Ollama antigo",
    valores(agentes.niveis_do_ollama(antigo, "codex")) == [None, "none", "low", "medium", "high"],
)
proprio = {"capabilities": ["thinking"], "thinking": {"values": ["low", "turbo"]}}
ver(
    "níveis: claude só recebe os que aceita",
    valores(agentes.niveis_do_ollama(proprio, "claude")) == [None, "low"],
)
ver(
    "contexto do modelo",
    agentes.contexto_do_ollama(ligado) == 65536 and agentes.contexto_do_ollama({}) is None,
)
ver("avisa contexto pequeno", "16 mil" in agentes.avisar_destino("claude", "ollama", 16384))
ver("não avisa com 64K", "recomendado" not in agentes.avisar_destino("claude", "ollama", 65536))
ver("diz que é nuvem", "enviado à OpenAI" in agentes.avisar_destino("codex", "conta"))

# Comando do opencode
cfg = lambda **k: json.loads(montar({"agente": "opencode", **k}, "http://api")[1]["OPENCODE_CONFIG_CONTENT"])
c = cfg(modelo="mimo-code:latest", nivel="none", permissao="perguntar")
modelo = {"model": "ollama/mimo-code"}
ver(
    "opencode: modelo e nível",
    c["model"] == "ollama/mimo-code"
    and c["provider"]["ollama"]["models"] == {"mimo-code": {"options": {"reasoningEffort": "none"}}},
)
ver(
    "opencode: fixa o modelo e o provedor",
    c["agent"] == {"build": modelo, "plan": modelo} and c["enabled_providers"] == ["ollama"],
)
ver(
    "opencode: sem modelos da nuvem",
    montar({"agente": "opencode", "modelo": "a"}, "")[1]["OPENCODE_DISABLE_FREE_MODELS"] == "1",
)
ver(
    "opencode: permissões",
    c["permission"] == {"edit": "ask", "bash": "ask", "execute": "ask"}
    and "permission" not in cfg(modelo="a", permissao="xyz"),
)
ver(
    "opencode: argumentos",
    montar(dict(agente="opencode", modelo="a", permissao="tudo", sessao="continuar"), "")[0]
    == ["opencode", "--standalone", "--auto", "--continue"],
)

# Comando do Claude Code
comando, env = montar(
    dict(agente="claude", origem="conta", modelo="opus", nivel="xhigh", permissao="plan", sessao="escolher"),
    "http://api",
)
ver(
    "claude na conta",
    comando == ["claude", "--model", "opus", "--effort", "xhigh", "--permission-mode", "plan", "--resume"]
    and env == {},
)
ver(
    "claude no padrão", montar(dict(agente="claude", origem="conta", permissao="padrao"), "")[0] == ["claude"]
)
comando, env = montar(
    dict(agente="claude", origem="ollama", modelo="q:1", nivel="none", contexto=65536), "http://api"
)
ver(
    "claude local: endereço e contexto",
    env["ANTHROPIC_BASE_URL"] == "http://api" and env["CLAUDE_CODE_MAX_CONTEXT_TOKENS"] == "65536",
)
modelos_usados = {v for k, v in env.items() if k.startswith("ANTHROPIC_DEFAULT_")} | {
    env["CLAUDE_CODE_SUBAGENT_MODEL"]
}
ver(
    "claude local: tarefas internas no mesmo modelo",
    comando == ["claude", "--model", "q:1"] and modelos_usados == {"q:1"},
)
ver(
    "claude local: remove outros serviços",
    env["CLAUDE_CODE_USE_BEDROCK"] is None and env["CLAUDE_CODE_USE_VERTEX"] is None,
)
ver(
    "claude local: sem modo automático",
    "auto" not in [p[0] for p in agentes.listar_permissoes("claude", "ollama")]
    and "auto" in [p[0] for p in agentes.listar_permissoes("claude", "conta")],
)

# Comando do Codex
comando, env = montar(
    dict(agente="codex", origem="conta", modelo="gpt-x", nivel="high", permissao="pasta", sessao="continuar"),
    "http://api",
)
ver(
    "codex na conta",
    comando
    == [
        "codex",
        "resume",
        "--last",
        "--model",
        "gpt-x",
        "-c",
        'model_reasoning_effort="high"',
        "--sandbox",
        "workspace-write",
        "--ask-for-approval",
        "on-request",
    ]
    and env == {},
)
comando, env = montar(dict(agente="codex", origem="ollama", modelo="q:1", contexto=65536), "http://api")
ver(
    "codex local",
    comando
    == [
        "codex",
        "--oss",
        "--local-provider",
        "ollama",
        "--no-daemon",
        "-c",
        "model_context_window=65536",
        "--model",
        "q:1",
    ]
    and env == {"CODEX_OSS_BASE_URL": "http://api/v1"},
)
catalogo = {
    "models": [
        dict(
            slug="gpt-a",
            display_name="GPT-A",
            visibility="list",
            supported_reasoning_levels=[dict(effort="low"), dict(effort="ultra")],
        ),
        dict(slug="oculto", visibility="hide"),
    ]
}
lidos = agentes.modelos_da_conta_codex(json.dumps(catalogo))
ver(
    "codex: lê o catálogo",
    [x[1] for x in lidos] == [None, "gpt-a"] and valores(lidos[1][2]) == [None, "low", "ultra"],
)
ver("codex: catálogo inválido não quebra", len(agentes.modelos_da_conta_codex("erro")) == 1)

# Programas falsos, antes dos reais no PATH, que anotam como foram chamados
raiz = Path(temporaria.name)
binarios = raiz / "bin"
binarios.mkdir()
projeto = raiz / "meu projeto 'x'"
projeto.mkdir()
anotar = f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{raiz}/term.tmp'; mv '{raiz}/term.tmp' '{raiz}/term.txt'\n"
(binarios / "tilix").write_text(anotar)
(raiz / "catalogo.json").write_text(json.dumps(catalogo))
for nome in agentes.NOMES:
    mostra = f'[ "$1" = debug ] && exec cat \'{raiz}/catalogo.json\'\npwd; printf \'%s\\n\' "$*" "$ANTHROPIC_BASE_URL" "[$CLAUDE_CODE_USE_VERTEX]"\n'
    (binarios / nome).write_text("#!/bin/sh\n" + mostra)
for arquivo in binarios.iterdir():
    arquivo.chmod(0o755)
caminho = os.environ["PATH"]
os.environ["PATH"] = f"{binarios}:{caminho}"


def abrir_janela():
    w.linha_agente.emit("activated")
    return janela(m.JanelaDeAgente)


def pronta():
    return espera(lambda: d.botao.get_sensitive())


def escolher(lista, valor):
    lista.set_selected([v for _, v in lista.itens].index(valor))


def terminal():
    texto = raiz / "term.txt"
    espera(texto.exists)
    linhas = texto.read_text().splitlines()
    texto.unlink()
    return linhas


ver("disponível com o Ollama parado", w.linha_agente.get_sensitive())
d = abrir_janela()
ver(
    "começa no opencode, só com o Ollama",
    pronta() and d.lista_agentes.valor() == "opencode" and len(d.lista_origens.itens) == 1,
)
ver("lista os modelos", valores(d.lista_modelos.itens) == ["mimo-code:latest", "pequeno:1b", "x<b>&y"])
escolher(d.lista_modelos, "pequeno:1b")
ver(
    "troca de modelo bloqueia até ter os níveis",
    not d.botao.get_sensitive() and pronta() and not d.lista_niveis.get_sensitive(),
)
ver("contexto não definido é avisado", "não define o contexto" in d.destino.get_text())
escolher(d.lista_modelos, "x<b>&y")
escolher(d.lista_modelos, "mimo-code:latest")
ver("troca rápida fica com o último", pronta() and valores(d.lista_niveis.itens) == [None, "none", "high"])

escolher(d.lista_agentes, "claude")
ver("claude: oferece Ollama e conta", pronta() and valores(d.lista_origens.itens) == ["ollama", "conta"])
ver("claude: automático só com a conta", "auto" not in valores(d.lista_permissoes.itens))
escolher(d.lista_niveis, "high")
escolher(d.lista_permissoes, "plan")
ver("explica a permissão", "plano" in d.lista_permissoes.get_subtitle())
d.pasta = str(projeto)
d.linha_pasta.set_subtitle(d.pasta)
foto(d, "agente-local.png")
d.botao.emit("clicked")
esperado = dict(
    origem="ollama",
    modelo="mimo-code:latest",
    nivel="high",
    contexto=65536,
    permissao="plan",
    sessao="nova",
    pasta=str(projeto),
)
ver(
    "salva as escolhas do agente",
    json.loads(m.ESCOLHAS.read_text()) == {"agente": "claude", "opcoes": {"claude": esperado}},
)
linhas = terminal()
ver(
    "abre o terminal na pasta",
    linhas[0] == f"--working-directory={projeto}" and "--entrar-no-agente" in linhas[1],
)

# O que roda dentro do terminal
env = {**os.environ, "XDG_CONFIG_HOME": str(raiz), "CLAUDE_CODE_USE_VERTEX": "1"}
r = sp.run(
    [sys.executable, "-B", m.__file__, "--entrar-no-agente"],
    capture_output=True,
    text=True,
    env=env,
    timeout=15,
)
ver(
    "entra na pasta com o comando certo",
    r.stdout.splitlines()
    == [
        str(projeto),
        "--model mimo-code:latest --effort high --permission-mode plan",
        "http://127.0.0.1:11434",
        "[]",
    ],
)

espera(lambda: janela(m.JanelaDeAgente) is None)
d = abrir_janela()
lembrado = pronta() and [
    x.valor() for x in (d.lista_agentes, d.lista_modelos, d.lista_niveis, d.lista_permissoes)
]
ver(
    "lembra a última escolha",
    lembrado == ["claude", "mimo-code:latest", "high", "plan"] and d.pasta == str(projeto),
)
escolher(d.lista_origens, "conta")
ver(
    "conta: modelos do Claude",
    pronta() and valores(d.lista_modelos.itens) == [None, "fable", "opus", "sonnet", "haiku"],
)
ver(
    "conta: avisa que vai para a nuvem",
    "enviado à Anthropic" in d.destino.get_text() and d.lista_permissoes.valor() == "plan",
)
foto(d, "agente-conta.png")
escolher(d.lista_agentes, "codex")
ver(
    "codex: começa pelo que é local",
    pronta() and d.lista_origens.valor() == "ollama" and d.lista_permissoes.valor() == "padrao",
)
escolher(d.lista_origens, "conta")
ver("codex: modelos do catálogo", pronta() and valores(d.lista_modelos.itens) == [None, "gpt-a"])
escolher(d.lista_modelos, "gpt-a")
ver("codex: esforços do modelo", valores(d.lista_niveis.itens) == [None, "low", "ultra"])
d.botao.emit("clicked")
terminal()
escolhas = json.loads(m.ESCOLHAS.read_text())
ver(
    "guarda as opções de cada agente",
    escolhas["agente"] == "codex" and escolhas["opcoes"]["claude"] == esperado,
)
espera(lambda: janela(m.JanelaDeAgente) is None)
d = abrir_janela()
pronta()
escolher(d.lista_agentes, "claude")
ver(
    "ao trocar de agente, volta o que era dele",
    pronta() and d.lista_permissoes.valor() == "plan" and d.lista_niveis.valor() == "high",
)

# Falhas
certo = m.API
m.API = "http://127.0.0.1:9"
d.carregar_modelos()
ver(
    "Ollama fora do ar é avisado",
    espera(lambda: "não respondeu" in d.destino.get_text()) and not d.botao.get_sensitive(),
)
escolher(d.lista_origens, "conta")
ver("a conta funciona sem o Ollama", pronta())
m.API = certo
originais, m.TERMINAIS = m.TERMINAIS, {"nao-existe-terminal": None}
d.botao.emit("clicked")
ver("sem terminal, a janela continua aberta", janela(m.JanelaDeAgente) is not None)
m.TERMINAIS = originais
d.close()

# Ação do ícone
sp.run([sys.executable, "-B", m.__file__, "--agente"], env=env, timeout=10)
ver("ação do ícone repete a última abertura", terminal()[0] == f"--working-directory={projeto}")
ver(
    "pasta apagada é avisada",
    "não existe mais" in m.abrir_terminal({"agente": "claude", "pasta": "/nao/existe"}),
)
os.environ["PATH"] = caminho
terminar()
