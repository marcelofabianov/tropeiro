"""Atalho do opencode: escolhas, terminal e comando, com programas falsos."""

from comum import *

ver(
    "níveis: liga e desliga",
    [v for _, v in m.listar_niveis(DETALHES["mimo-code:latest"])] == [None, "none", "high"],
)
ver("níveis: com nome", [v for _, v in m.listar_niveis(DETALHES["x<b>&y"])] == [None, "low", "high", "max"])
ver("níveis: sem raciocínio", m.listar_niveis(DETALHES["pequeno:1b"]) == [("Padrão do modelo", None)])
ver(
    "níveis: Ollama antigo",
    [v for _, v in m.listar_niveis({"capabilities": ["thinking"]})]
    == [None, "none", "low", "medium", "high"],
)
ver("atalho bloqueado com serviço parado", not w.linha_opencode.get_sensitive())
w.botao.emit("clicked")
espera(lambda: w.linha_opencode.get_sensitive())

# Terminal e opencode falsos: anotam como foram chamados.
raiz = Path(temporaria.name)
binarios = raiz / "bin"
binarios.mkdir()
projeto = raiz / "meu projeto 'x'"
projeto.mkdir()
(binarios / "term-falso").write_text(
    f"#!/bin/sh\nprintf '%s\\n' \"$@\" > '{raiz}/term.tmp'; mv '{raiz}/term.tmp' '{raiz}/term.txt'\n"
)
(binarios / "opencode").write_text('#!/bin/sh\npwd; printf \'%s\\n\' "$*" "$OPENCODE_CONFIG_CONTENT"\n')
for b in binarios.iterdir():
    b.chmod(0o755)
caminho = os.environ["PATH"]
os.environ["PATH"] = f"{binarios}:{caminho}"
originais = m.TERMINAIS
m.TERMINAIS = {"term-falso": lambda pasta, comando: [pasta, *comando]}

w.linha_opencode.emit("activated")
d = janela(m.JanelaDoOpencode)
ver(
    "lista os modelos",
    espera(lambda: d.modelos == ["mimo-code:latest", "pequeno:1b", "x<b>&y"] and d.botao.get_sensitive()),
)
d.lista_modelos.set_selected(1)
ver(
    "sem raciocínio: nível bloqueado",
    not d.botao.get_sensitive()
    and espera(lambda: d.botao.get_sensitive())
    and not d.lista_niveis.get_sensitive(),
)
d.lista_modelos.set_selected(2)
d.lista_modelos.set_selected(0)
ver(
    "troca rápida fica com o último modelo",
    espera(lambda: d.botao.get_sensitive()) and [v for _, v in d.niveis] == [None, "none", "high"],
)
d.lista_niveis.set_selected(1)
ver("permissão começa no padrão", d.lista_permissoes.get_selected() == 0)
d.lista_permissoes.set_selected(1)
ver("explica a permissão", "Pede aprovação" in d.lista_permissoes.get_subtitle())
d.pasta = str(projeto)
d.linha_pasta.set_subtitle(d.pasta)
foto(d, "opencode.png")
d.botao.emit("clicked")
ver(
    "salva as escolhas",
    json.loads(m.ESCOLHAS.read_text())
    == {"modelo": "mimo-code:latest", "nivel": "none", "permissao": "perguntar", "pasta": str(projeto)},
)
ver(
    "abre o terminal na pasta",
    espera(lambda: (raiz / "term.txt").exists())
    and (raiz / "term.txt").read_text().splitlines()
    == [str(projeto), sys.executable, m.__file__, "--entrar-no-opencode"],
)
espera(lambda: janela(m.JanelaDoOpencode) is None)
d = m.JanelaDoOpencode(w)
ver(
    "lembra a última escolha",
    espera(lambda: d.botao.get_sensitive())
    and d.modelo_escolhido() == "mimo-code:latest"
    and d.lista_niveis.get_selected() == 1
    and d.lista_permissoes.get_selected() == 1
    and d.pasta == str(projeto),
)
m.TERMINAIS = {"nao-existe-terminal": None}
d.botao.emit("clicked")
ver("sem terminal, a janela continua aberta", janela(m.JanelaDoOpencode) is not None)
d.close()
m.TERMINAIS = originais

# O comando que roda dentro do terminal.
r = sp.run(
    [sys.executable, m.__file__, "--entrar-no-opencode"],
    capture_output=True,
    text=True,
    env={**os.environ, "XDG_CONFIG_HOME": str(raiz)},
)
linhas = r.stdout.splitlines()
cfg = json.loads(linhas[2])
ver(
    "entra na pasta com o modelo e o nível",
    linhas[:2] == [str(projeto), "--standalone"]
    and cfg["model"] == "ollama/mimo-code"
    and cfg["provider"]["ollama"]["models"] == {"mimo-code": {"options": {"reasoningEffort": "none"}}},
)

ver("envia as regras de permissão", cfg["permission"] == {"edit": "ask", "bash": "ask", "execute": "ask"})
ver(
    "aprovar tudo usa --auto",
    m.montar_comando_opencode("oc", {"permissao": "tudo"}) == ["oc", "--standalone", "--auto"],
)
ver(
    "valor desconhecido vira padrão",
    "permission" not in m.configurar_opencode({"modelo": "a", "permissao": "xyz"}),
)

restrito = m.ambiente_opencode({"modelo": "a"})["OPENCODE_DISABLE_FREE_MODELS"] == "1"
ver(
    "fixa o modelo nos agentes",
    cfg["agent"]["build"] == cfg["agent"]["plan"] == {"model": "ollama/mimo-code"},
)
ver("restringe ao Ollama", cfg["enabled_providers"] == ["ollama"] and restrito)

# Ação do ícone: abre direto com a última escolha. O "tilix" falso fica antes do real no PATH.
(binarios / "term-falso").rename(binarios / "tilix")
(raiz / "term.txt").unlink()
sp.run(
    [sys.executable, "-B", m.__file__, "--opencode"],
    env={**os.environ, "XDG_CONFIG_HOME": str(raiz)},
    timeout=10,
)
ver(
    "ação do ícone repete a última escolha",
    espera(lambda: (raiz / "term.txt").exists())
    and (raiz / "term.txt").read_text().splitlines()[0] == f"--working-directory={projeto}",
)
os.environ["PATH"] = caminho
terminar()
