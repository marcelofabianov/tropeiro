#!/usr/bin/env python3
"""Gera as imagens do GUIA.md com dados de exemplo, sem tocar no Ollama real.

Uso: python3 -B docs/gerar_imagens.py
"""

import atexit
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
IMAGENS = RAIZ / "docs" / "imagens"
UNIDADE = Path(os.environ["XDG_RUNTIME_DIR"]) / "systemd/user/ollama-monitor-teste-gerar_imagens.service"


def systemctl(*args):
    subprocess.run(["systemctl", "--user", *args], check=False, stderr=subprocess.DEVNULL)


def limpar():
    systemctl("disable", "--now", UNIDADE.name)
    UNIDADE.unlink(missing_ok=True)
    systemctl("daemon-reload")


UNIDADE.parent.mkdir(parents=True, exist_ok=True)
UNIDADE.write_text("[Service]\nExecStart=/usr/bin/sleep 300\n[Install]\nWantedBy=default.target\n")
atexit.register(limpar)
systemctl("daemon-reload")
systemctl("enable", UNIDADE.name)

os.environ["FOTOS"] = str(IMAGENS)
sys.path.insert(0, str(RAIZ / "testes"))
import comum as c  # noqa: E402

m, w = c.m, c.w
c.M[:] = [c.carregado("qwen3:8b", 290, 6_100_000_000), c.carregado("gemma3:4b", 100, 4_300_000_000)]
c.I[:] = [
    dict(name="gpt-oss:20b", size=13_800_000_000, details=dict(parameter_size="20.9B")),
    dict(name="qwen3:8b", size=5_200_000_000, details=dict(parameter_size="8.2B")),
    dict(name="gemma3:4b", size=3_300_000_000, details=dict(parameter_size="4.3B")),
    dict(name="llama3.2:3b", size=2_000_000_000, details=dict(parameter_size="3.2B")),
]
c.DETALHES["qwen3:8b"] = dict(capabilities=["thinking"], thinking=dict(values=[False, True]))

placa = Path(c.temporaria.name) / "placas/card0/device"
placa.mkdir(parents=True)
exemplo = dict(gpu_busy_percent=62, mem_info_vram_used=10_900_000_000, mem_info_vram_total=12_900_000_000)
for nome, valor in exemplo.items():
    (placa / nome).write_text(str(valor))
w.gpu = placa
w.mostrar_gpu()

linhas = ["systemd[1]: Started ollama.service - Ollama Service."]
linhas += [
    'ollama[1000]: time=2026-01-15T09:00:01 level=INFO msg="Listening on 127.0.0.1:11434"',
    'ollama[1000]: time=2026-01-15T09:00:01 level=INFO msg="inference compute" library=ROCm',
    'ollama[1000]: [GIN] 2026/01/15 - 09:02:10 | 200 | 2.71ms | 127.0.0.1 | GET "/api/tags"',
    'ollama[1000]: [GIN] 2026/01/15 - 09:02:18 | 200 | 7.84s | 127.0.0.1 | POST "/v1/chat/completions"',
]
arquivo = Path(c.temporaria.name) / "log.txt"
arquivo.write_text("".join(f"jan 15 09:00:01 computador {linha}\n" for linha in linhas))
m.JOURNALCTL = ["sh", "-c", f"cat '{arquivo}'"]


def dialogo_de(janela):
    c.espera(lambda: janela.get_visible_dialog() is not None)
    return janela.get_visible_dialog()


c.espera(lambda: w.chave.get_active() and w.chave.get_sensitive())
c.foto(w, "parado.png")
w.botao.emit("clicked")
c.espera(lambda: len(w.linhas) == 2 and not w.ocupado)
c.foto(w, "principal.png")

w.botao.emit("clicked")
dialogo = dialogo_de(w)
c.foto(w, "confirmar-parada.png")
dialogo.force_close()

w.linha_modelos.emit("activated")
modelos = c.janela(m.JanelaDeModelos)
c.espera(lambda: len(modelos.linhas) == 4)
c.foto(modelos, "modelos-instalados.png")
modelos.linhas[-1].botao.emit("clicked")
dialogo = dialogo_de(modelos)
c.foto(modelos, "apagar-modelo.png")
dialogo.force_close()
modelos.close()

c.DETALHES["qwen3:8b"]["parameters"] = "num_ctx 65536"
c.agentes.instalados = lambda: list(c.agentes.NOMES)
w.linha_agente.emit("activated")
agente = c.janela(m.JanelaDeAgente)


def escolher(lista, valor):
    lista.set_selected([v for _, v in lista.itens].index(valor))
    c.espera(lambda: agente.botao.get_sensitive())


c.espera(lambda: agente.botao.get_sensitive())
agente.linha_pasta.set_subtitle("/home/voce/projetos/meu-site")
escolher(agente.lista_modelos, "qwen3:8b")
escolher(agente.lista_niveis, "high")
escolher(agente.lista_permissoes, "perguntar")
c.foto(agente, "agente-local.png")
escolher(agente.lista_agentes, "claude")
escolher(agente.lista_origens, "conta")
escolher(agente.lista_modelos, "opus")
escolher(agente.lista_niveis, "high")
escolher(agente.lista_permissoes, "plan")
agente.linha_pasta.set_subtitle("/home/voce/projetos/meu-site")
c.foto(agente, "agente-conta.png")
agente.close()

logs = m.JanelaDeLogs(w)
logs.set_default_size(900, 260)
logs.present()
c.espera(lambda: logs.atualizar.get_sensitive())
c.foto(logs, "logs.png")
logs.close()
w.close()
print("Imagens geradas em", IMAGENS)
