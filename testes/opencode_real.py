"""Abre o opencode instalado, com dados isolados e a API falsa, e confere modelo, nível e permissões.

São quatro cópias simultâneas; mais do que isso as deixa lentas demais para abrir a tempo.
"""

import fcntl
import pty
import re
import select
import shutil
import signal
import struct
import termios

from comum import *

agentes.completar_path()
opencode = agentes.shutil.which("opencode")
if not opencode:
    print("PULADO opencode não instalado")
    terminar()


def pasta_do_projeto(numero):
    return Path(temporaria.name) / f"opencode-{numero}" / "projeto"


def ambiente(numero, escolhas):
    base = Path(temporaria.name) / f"opencode-{numero}"
    for pasta in ("config/opencode", "data", "state", "cache", "projeto"):
        (base / pasta).mkdir(parents=True)
    pessoal = Path.home() / ".config/opencode/opencode.json"
    if pessoal.exists():
        shutil.copy(pessoal, base / "config/opencode")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("OPENCODE", "HERDR", "ORCA"))}
    env |= {f"XDG_{x.upper()}_HOME": str(base / x) for x in ("config", "data", "state", "cache")}
    env |= {"TERM": "xterm-256color", **agentes.montar({"agente": "opencode", **escolhas}, m.API)[1]}
    return env


def abrir(numero, escolhas):
    env = ambiente(numero, escolhas)
    processo, tela = pty.fork()
    if processo == 0:
        os.chdir(pasta_do_projeto(numero))
        comando = agentes.montar({"agente": "opencode", **escolhas}, m.API)[0]
        os.execve(opencode, [*comando, "--prompt", "diga oi"], env)
    fcntl.ioctl(tela, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
    return processo, tela


def fechar(processo, tela):
    for sinal in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.kill(processo, sinal)
        except ProcessLookupError:
            break
        time.sleep(0.3)
    os.waitpid(processo, 0)
    os.close(tela)


def acompanhar(abertos, modelos, pronto, limite=40):
    """Lê as telas até pronto(textos) ou o limite; fecha tudo e devolve o texto de cada uma."""
    telas = {tela: numero for numero, (_, tela) in enumerate(abertos)}
    textos = [b""] * len(abertos)
    inicio = time.time()
    confirmar = inicio + 5
    while time.time() - inicio < limite and not pronto(textos):
        for tela in select.select(list(telas), [], [], 0.1)[0]:
            try:
                textos[telas[tela]] += os.read(tela, 65536)
            except OSError:
                del telas[tela]
        if time.time() > confirmar:
            # Às vezes a pergunta só fica escrita: Enter a envia. Quem já enviou não recebe,
            # porque o Enter aprovaria um pedido de permissão.
            confirmar = time.time() + 3
            enviados = {c["model"] for c in conversas}
            for tela, numero in telas.items():
                if modelos[numero] not in enviados:
                    os.write(tela, b"\r")
    for processo, tela in abertos:
        fechar(processo, tela)
    return textos


CASOS = {  # permissão: (modelo escolhido, nível, modelo enviado)
    "padrao": ("mimo-code:latest", "none", "mimo-code"),
    "perguntar": ("huihui_ai/gemma-4-abliterated:12b", "high", "huihui_ai/gemma-4-abliterated:12b"),
    "leitura": ("gemma4:latest", None, "gemma4"),
    "tudo": ("pequeno:1b", None, "pequeno:1b"),
}
pastas = {modo: pasta_do_projeto(numero) for numero, modo in enumerate(CASOS)}
enviados = [enviado for _, _, enviado in CASOS.values()]
ferramentas_em.update(zip(enviados, pastas.values()))


def fez(modo):
    return [(pastas[modo] / nome).exists() for nome in ("comando.txt", "escrito.txt")]


def ferramentas(modo):
    pedidos_do_modo = [c for c in conversas if c["model"] == CASOS[modo][2]]
    return {f["function"]["name"] for c in pedidos_do_modo for f in c.get("tools", [])}


def pronto(textos):
    perguntou = b"Permission required" in textos[1]
    return perguntou and ferramentas("leitura") and all(fez("padrao") + fez("tudo"))


abertos = [
    abrir(numero, {"modelo": modelo, "nivel": nivel, "permissao": modo})
    for numero, (modo, (modelo, nivel, _)) in enumerate(CASOS.items())
]
textos = acompanhar(abertos, enviados, pronto)
for enviado, texto in zip(enviados, textos):
    if enviado not in {c["model"] for c in conversas}:
        limpo = re.sub(rb"\x1b(\[[0-9;?<>=]*[a-zA-Z]|[\]P_].*?(\x07|\x1b\\))|\s+", b" ", texto)
        print(f"{enviado} não enviou a pergunta. Fim da tela:", limpo[-600:].decode(errors="ignore"))

for modelo, nivel, enviado in CASOS.values():
    recebidos = [c.get("reasoning_effort") for c in conversas if c["model"] == enviado]
    ver(f"{modelo} com nível {nivel}", bool(recebidos) and set(recebidos) == {nivel})
ver("nenhum outro modelo foi chamado", {c["model"] for c in conversas} == set(enviados))
ver("padrão: executa e grava sem perguntar", fez("padrao") == [True, True])
ver("perguntar: para no pedido de permissão", b"Permission required" in textos[1])
ver("perguntar: não executa nem grava sem resposta", fez("perguntar") == [False, False])
restritas = {"edit", "write", "shell", "execute"}
ver("leitura: só tem ferramentas de leitura", "read" in ferramentas("leitura") - restritas)
ver("leitura: sem edição, comandos ou scripts", not ferramentas("leitura") & restritas)
ver("leitura: não executa nem grava", fez("leitura") == [False, False])
ver("aprovar tudo: executa e grava", fez("tudo") == [True, True])
# Sem outro provedor na lista, o opencode não tem como recorrer à nuvem.
lista = sp.run(
    [opencode, "models", "--standalone"],
    capture_output=True,
    text=True,
    timeout=30,
    env=ambiente(9, {"modelo": "gemma4"}),
)
oferecidos = lista.stdout.split()
ver("só oferece modelos do Ollama", bool(oferecidos) and all(o.startswith("ollama/") for o in oferecidos))
terminar()
