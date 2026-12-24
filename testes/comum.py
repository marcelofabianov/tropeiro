"""Base dos testes: serviço temporário do usuário e API falsa. Rode com testes/rodar.sh."""

import json
import os
import subprocess as sp
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ollama_monitor as m  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402

falhar = False  # a API falsa responde com erro 500
falhas = 0


def carregado(nome, segundos, tamanho=7674160741, gpu=None):
    prazo = datetime.now().astimezone() + timedelta(seconds=segundos)
    vram = tamanho if gpu is None else gpu
    return dict(name=nome, size=tamanho, size_vram=vram, expires_at=prazo.isoformat())


M = [carregado("mimo-code:latest", 290), carregado("a<b>&c:7b", 9e9, 4_000_000_000, 1_000_000_000)]
I = [
    dict(name="pequeno:1b", size=1_000_000_000, details={}),
    dict(name="mimo-code:latest", size=6550811049, details=dict(parameter_size="9.0B")),
    dict(name="x<b>&y", size=9608350718, details=None),
]
DETALHES = {
    "pequeno:1b": dict(capabilities=["completion"]),
    "mimo-code:latest": dict(capabilities=["thinking"], thinking=dict(values=[False, True], default=True)),
    "x<b>&y": dict(capabilities=["thinking"], thinking=dict(values=["low", True, "high", "max"])),
}
pedidos, apagados, conversas = [], [], []
ferramentas_em = {}  # modelo: pasta onde o modelo falso tenta executar um comando e gravar


def pedir_ferramenta(dados):
    """Resposta em que o modelo pede primeiro um comando e depois uma escrita, se puder."""
    pasta = ferramentas_em.get(dados["model"])
    disponiveis = {f["function"]["name"]: f["function"]["parameters"] for f in dados.get("tools", [])}
    feitos = sum(mensagem["role"] == "tool" for mensagem in dados["messages"])
    nome = ["shell", "write", None][min(feitos, 2)]
    if not pasta or nome not in disponiveis:
        return None
    argumentos = {campo: "teste" for campo in disponiveis[nome].get("required", [])}
    if nome == "shell":
        argumentos["command"] = f"touch '{pasta}/comando.txt'"
    else:
        argumentos |= {campo: f"{pasta}/escrito.txt" for campo in argumentos if "ath" in campo}
    funcao = {"name": nome, "arguments": json.dumps(argumentos)}
    chamada = {"index": 0, "id": f"c{feitos}", "type": "function", "function": funcao}
    return {"role": "assistant", "tool_calls": [chamada]}, "tool_calls"


class ApiFalsa(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def ler(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def responder(self, codigo, corpo):
        self.send_response(codigo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        lista = I if self.path == "/api/tags" else M
        self.responder(200, json.dumps({"models": lista}).encode())

    def do_POST(self):
        dados = self.ler()
        if self.path == "/v1/chat/completions":
            conversas.append(dados)
            delta, fim = pedir_ferramenta(dados) or ({"role": "assistant", "content": "ok"}, "stop")
            partes = [{"index": 0, "delta": delta}, {"index": 0, "delta": {}, "finish_reason": fim}]
            base = dict(id="x", object="chat.completion.chunk", model=dados["model"])
            eventos = [f"data: {json.dumps(dict(base, choices=[parte]))}\n\n" for parte in partes]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            self.wfile.write("".join([*eventos, "data: [DONE]\n\n"]).encode())
            return
        if self.path == "/api/show":
            self.responder(200, json.dumps(DETALHES.get(dados["model"], {})).encode())
            return
        pedidos.append((self.path, dados))
        if falhar:
            self.responder(500, b"{}")
            return
        M[:] = [x for x in M if x["name"] != dados["model"]]
        self.responder(200, b'{"done_reason": "unload"}')

    def do_DELETE(self):
        dados = self.ler()
        apagados.append((self.path, dados))
        if falhar:
            self.responder(500, b"{}")
            return
        I[:] = [x for x in I if x["name"] != dados["model"]]
        self.responder(200, b"")


def espera(condicao, limite=8):
    fim = time.time() + limite
    contexto = GLib.MainContext.default()
    while time.time() < fim:
        while contexto.pending():
            contexto.iteration(False)
        if condicao():
            return True
        time.sleep(0.02)
    return False


def foto(janela, nome):
    """Salva a imagem da janela na pasta da variável FOTOS, se definida."""
    if not os.environ.get("FOTOS"):
        return
    espera(lambda: False, 0.8)
    pintura, quadro = Gtk.WidgetPaintable.new(janela), Gtk.Snapshot()
    pintura.snapshot(quadro, janela.get_width(), janela.get_height())
    textura = janela.get_native().get_renderer().render_texture(quadro.to_node(), None)
    textura.save_to_png(f"{os.environ['FOTOS']}/{nome}")


def ver(nome, passou):
    global falhas
    falhas += not passou
    print("OK    " if passou else "FALHOU", nome)


def terminar():
    w.close()
    sys.exit(1 if falhas else 0)


def do_systemd(*args):
    return sp.run(m.SYSTEMCTL + list(args), capture_output=True, text=True)


def ativo():
    return do_systemd("is-active", "-q", m.SERVICO).returncode == 0


def pid():
    return do_systemd("show", "-P", "MainPID", m.SERVICO).stdout.strip()


def hab():
    return do_systemd("is-enabled", m.SERVICO).stdout.strip()


def janela(classe):
    return next((x for x in Gtk.Window.list_toplevels() if isinstance(x, classe)), None)


srv = ThreadingHTTPServer(("127.0.0.1", 0), ApiFalsa)
threading.Thread(target=srv.serve_forever, daemon=True).start()
temporaria = tempfile.TemporaryDirectory()
real = m.API
m.API = f"http://127.0.0.1:{srv.server_port}"
m.SYSTEMCTL = ["systemctl", "--user"]
m.JOURNALCTL = ["journalctl", "--user"]
m.SERVICO = f"ollama-monitor-teste-{Path(sys.argv[0]).stem}.service"
m.ESCOLHAS = Path(temporaria.name) / "ollama-monitor" / "opencode.json"
app = m.Aplicativo()
app.set_application_id(None)
app.register(None)
w = m.Janela(app)
w.present()
espera(lambda: w.estado == "inactive")
