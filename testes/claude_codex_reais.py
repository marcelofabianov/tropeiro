"""Roda o Claude Code e o Codex instalados com modelo do Ollama e confere o que enviam.

Usa configuração isolada, a API falsa e a internet barrada. Nenhuma conta é usada.
"""

from comum import *

agentes.completar_path()
MODELO = "mimo-code:latest"  # precisa estar na lista da API falsa: o Codex baixa o que falta
PERGUNTA = "pergunta-de-teste"


def rodar(agente, nivel, permissao):
    """Roda sem interface, com o comando e o ambiente do aplicativo; devolve os pedidos recebidos."""
    conversas.clear()
    pasta = Path(temporaria.name) / f"{agente}-{nivel}"
    (pasta / "projeto").mkdir(parents=True)
    escolhas = dict(agente=agente, origem="ollama", modelo=MODELO, nivel=nivel, permissao=permissao)
    comando, variaveis = agentes.montar({**escolhas, "contexto": 65536}, m.API)
    if agente == "claude":
        comando += ["-p", PERGUNTA]
    else:  # "codex exec" não tem as opções que só existem na interface
        aprovacao = comando.index("--ask-for-approval")
        del comando[aprovacao : aprovacao + 2]
        comando.remove("--no-daemon")
        comando[1:1] = ["exec", "--skip-git-repo-check"]
        comando.append(PERGUNTA)
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC", "CODEX", "OPENAI"))
    }
    env |= {nome: m.API for nome in ("HTTPS_PROXY", "https_proxy")}
    env |= {nome: "127.0.0.1,localhost" for nome in ("NO_PROXY", "no_proxy")}
    env |= {"CLAUDE_CONFIG_DIR": str(pasta), "CODEX_HOME": str(pasta)}
    env |= {k: v for k, v in variaveis.items() if v is not None}
    r = sp.run(
        comando, env=env, cwd=pasta / "projeto", capture_output=True, text=True, timeout=40, stdin=sp.DEVNULL
    )
    if r.returncode or "ok" not in r.stdout:
        print(agente, "saiu com", r.returncode, r.stdout[-300:], r.stderr[-300:])
    return list(conversas), r


def so_o_modelo(recebidos):
    return (
        bool(recebidos) and {c["model"] for c in recebidos} == {MODELO} and PERGUNTA in json.dumps(recebidos)
    )


if agentes.shutil.which("claude"):
    recebidos, r = rodar("claude", "high", "plan")
    ver("claude: só o modelo escolhido, na API local", so_o_modelo(recebidos))
    ver("claude: esforço", recebidos and recebidos[-1].get("output_config", {}).get("effort") == "high")
    ver("claude: não supõe 1 milhão de tokens", "1m tokens" not in r.stderr)
    recebidos, _ = rodar("claude", "none", "manual")
    ver(
        "claude: sem raciocínio",
        so_o_modelo(recebidos) and recebidos[-1].get("thinking", {}).get("type") != "adaptive",
    )
    print("   ", "raciocínio enviado:", recebidos and recebidos[-1].get("thinking"))
else:
    print("PULADO claude não instalado")

if agentes.shutil.which("codex"):
    for nivel, permissao in (("high", "leitura"), ("none", "pasta-direto")):
        recebidos, r = rodar("codex", nivel, permissao)
        ver(f"codex: só o modelo escolhido, na API local ({nivel})", so_o_modelo(recebidos))
        ver(
            f"codex: esforço {nivel}", recebidos and recebidos[-1].get("reasoning", {}).get("effort") == nivel
        )
        sandbox = "read-only" if permissao == "leitura" else "workspace-write"
        ver(f"codex: sandbox {sandbox}", f"sandbox: {sandbox}" in r.stderr)
else:
    print("PULADO codex não instalado")
print("   ", "acessos externos barrados:", sorted(set(externos)))
terminar()
