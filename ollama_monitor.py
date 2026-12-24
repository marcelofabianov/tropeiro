#!/usr/bin/env python3
"""Janela simples para gerenciar o serviço do Ollama (systemd) e a memória dos modelos."""

import json
import os
import shlex
import shutil
import sys
import threading
import urllib.request
from datetime import datetime
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

import agentes  # noqa: E402

SYSTEMCTL = ["systemctl"]
JOURNALCTL = ["journalctl"]
SERVICO = "ollama.service"
ESCOLHAS = Path(GLib.get_user_config_dir()) / "ollama-monitor" / "agente.json"
# Terminais aceitos, em ordem de preferência, e como cada um recebe a pasta e o comando.
TERMINAIS = {
    "tilix": lambda pasta, comando: [f"--working-directory={pasta}", f"--command={shlex.join(comando)}"],
    "ghostty": lambda pasta, comando: [f"--working-directory={pasta}", "-e", *comando],
    "ptyxis": lambda pasta, comando: ["--new-window", f"--working-directory={pasta}", "--", *comando],
}
LINHAS_DO_LOG = 200  # exibidas
LINHAS_LIDAS = 5000  # lidas, antes de tirar as consultas a /api/ps
API = "http://127.0.0.1:11434"
PLACAS = Path("/sys/class/drm")
INTERVALO_SEGUNDOS = 2

# estado do systemd: (título, descrição)
ESTADOS = {
    "active": ("Em execução", "O Ollama está ligado."),
    "inactive": ("Parado", "O Ollama está desligado."),
    "failed": ("Falhou", "O serviço parou por causa de um erro."),
    "activating": ("Iniciando…", "Aguarde um instante."),
    "reiniciando": ("Reiniciando…", "Aguarde um instante."),
    "deactivating": ("Parando…", "Aguarde um instante."),
}
DESCONHECIDO = ("Estado desconhecido", "Não foi possível consultar o serviço.")


def executar(comando, ao_terminar):
    """Roda o comando sem travar a janela; chama ao_terminar(ok, saída, erro)."""
    try:
        processo = Gio.Subprocess.new(
            comando,
            Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE,
        )
    except GLib.Error as erro:
        ao_terminar(False, "", erro.message)
        return

    def concluir(proc, resultado):
        try:
            _, saida, erro = proc.communicate_utf8_finish(resultado)
        except GLib.Error as falha:
            ao_terminar(False, "", falha.message)
            return
        ao_terminar(proc.get_successful(), saida.strip(), erro.strip())

    processo.communicate_utf8_async(None, None, concluir)


def chamar_api(caminho, dados, ao_terminar, metodo=None):
    """Chama a API do Ollama fora da thread da janela; chama ao_terminar(resposta, erro)."""

    def trabalhar():
        resposta, erro = None, None
        try:
            corpo = None if dados is None else json.dumps(dados).encode()
            pedido = urllib.request.Request(
                API + caminho,
                data=corpo,
                headers={"Content-Type": "application/json"},
                method=metodo,
            )
            with urllib.request.urlopen(pedido, timeout=5 if dados is None else 30) as retorno:
                resposta = json.loads(retorno.read() or b"{}")  # apagar responde sem corpo
        except (OSError, ValueError) as falha:
            erro = str(falha)
        GLib.idle_add(ao_terminar, resposta, erro)

    threading.Thread(target=trabalhar, daemon=True).start()


def em_gb(tamanho):
    return f"{tamanho / 1e9:.1f} GB".replace(".", ",")


def ler_numero(arquivo):
    try:
        return int(arquivo.read_text())
    except (OSError, ValueError):
        return None


def achar_gpu():
    """Pasta da placa com mais memória que informa o uso ao kernel (driver amdgpu), ou None."""
    placas = [arquivo.parent for arquivo in PLACAS.glob("card*/device/mem_info_vram_total")]
    return max(placas, key=lambda placa: ler_numero(placa / "mem_info_vram_total") or 0, default=None)


def descrever_memoria(modelo):
    total, gpu = modelo.get("size", 0), modelo.get("size_vram", 0)
    texto = em_gb(total)
    if total and gpu >= total:
        return f"{texto} na GPU"
    if total and gpu:
        return f"{texto}, {gpu * 100 // total}% na GPU"
    return f"{texto} na RAM"


def descrever_prazo(modelo):
    try:
        prazo = datetime.fromisoformat(modelo["expires_at"])
        segundos = (prazo - datetime.now().astimezone()).total_seconds()
    except (KeyError, TypeError, ValueError):
        return "prazo desconhecido"
    if segundos <= 0:
        return "sendo liberado"
    if segundos > 365 * 86400:  # keep_alive negativo: o Ollama usa uma data muito distante
        return "sem prazo para sair"
    if segundos < 60:
        return "sai em menos de 1 min"
    if segundos < 3600:
        return f"sai em {int(segundos // 60)} min"
    return f"sai em {int(segundos // 3600)} h"


def ler_escolhas():
    """Último agente aberto e as opções de cada um: {"agente": ..., "opcoes": {agente: {...}}}."""
    try:
        escolhas = json.loads(ESCOLHAS.read_text())
        return {"agente": escolhas["agente"], "opcoes": dict(escolhas["opcoes"])}
    except (OSError, ValueError, KeyError, TypeError):
        return {"agente": None, "opcoes": {}}


def ultima_abertura():
    """Opções do último agente aberto, ou None."""
    escolhas = ler_escolhas()
    opcoes = escolhas["opcoes"].get(escolhas["agente"])
    return {**opcoes, "agente": escolhas["agente"]} if opcoes else None


def abrir_terminal(escolhas):
    """Abre o terminal que vai rodar entrar_no_agente(); devolve a mensagem de erro ou None."""
    if escolhas["agente"] not in agentes.instalados():
        return f"{agentes.NOMES.get(escolhas['agente'], 'O agente')} não foi encontrado."
    pasta = escolhas["pasta"]
    if not Path(pasta).is_dir():
        return f"A pasta não existe mais: {pasta}"
    for terminal, montar in TERMINAIS.items():
        if shutil.which(terminal):
            comando = [sys.executable, os.path.abspath(__file__), "--entrar-no-agente"]
            try:
                Gio.Subprocess.new([terminal, *montar(pasta, comando)], Gio.SubprocessFlags.NONE)
            except GLib.Error as erro:
                return erro.message
            return None
    return f"Nenhum terminal encontrado ({', '.join(TERMINAIS)})."


def entrar_no_agente():
    """Já dentro do terminal: troca este processo pelo agente, com as escolhas salvas."""
    escolhas = ultima_abertura()
    if not escolhas or escolhas["agente"] not in agentes.instalados():
        sys.exit("Escolha o agente no Ollama Monitor e confira se ele está instalado.")
    comando, ambiente = agentes.montar(escolhas, API)
    for nome, valor in ambiente.items():
        if valor is None:
            os.environ.pop(nome, None)
        else:
            os.environ[nome] = valor
    os.chdir(escolhas["pasta"])
    os.execvp(comando[0], comando)


def fechar_com_esc(janela):
    atalhos = Gtk.ShortcutController()
    atalhos.add_shortcut(
        Gtk.Shortcut.new(
            Gtk.ShortcutTrigger.parse_string("Escape"), Gtk.NamedAction.new("window.close")
        )
    )
    janela.add_controller(atalhos)


class JanelaDeLogs(Adw.Window):
    """Últimas linhas do log do serviço, com botão para atualizar."""

    def __init__(self, principal):
        super().__init__(
            title="Logs do Ollama", transient_for=principal, default_width=900, default_height=600
        )
        self.seguir_fim = False
        self.ajuste_pendente = False
        self.prazo = 0  # temporizador que encerra o acompanhamento
        self.texto = Gtk.TextView(
            editable=False,
            cursor_visible=False,
            monospace=True,
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            left_margin=12,
            right_margin=12,
            top_margin=12,
            bottom_margin=12,
        )
        self.atualizar = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text="Atualizar")
        self.atualizar.connect("clicked", lambda _botao: self.carregar())

        cabecalho = Adw.HeaderBar()
        cabecalho.pack_start(self.atualizar)
        rolagem = Gtk.ScrolledWindow(child=self.texto, vexpand=True)
        self.posicao = rolagem.get_vadjustment()
        self.posicao.connect("changed", self.ao_mudar_tamanho)
        conteudo = Adw.ToolbarView(content=rolagem)
        conteudo.add_top_bar(cabecalho)
        self.set_content(conteudo)

        fechar_com_esc(self)
        self.carregar()

    def carregar(self):
        self.atualizar.set_sensitive(False)
        comando = ["--unit", SERVICO, "--lines", str(LINHAS_LIDAS), "--no-pager", "--quiet"]
        executar(JOURNALCTL + comando, self.ao_carregar)

    def ao_carregar(self, ok, saida, erro):
        self.atualizar.set_sensitive(True)
        if not ok:
            saida = f"Não foi possível ler os logs: {erro or 'o comando falhou.'}"
        else:
            # Esta janela consulta /api/ps a cada 2 segundos, e o Ollama registra cada consulta.
            linhas = [
                linha
                for linha in saida.splitlines()
                if not ("[GIN]" in linha and linha.endswith('"/api/ps"'))
            ]
            saida = "\n".join(linhas[-LINHAS_DO_LOG:])
        self.texto.get_buffer().set_text(saida or erro or "Nenhum registro encontrado.")
        self.seguir_fim = True
        if self.prazo:
            GLib.source_remove(self.prazo)
        self.prazo = GLib.timeout_add(500, self.soltar_rolagem)
        self.ao_mudar_tamanho(self.posicao)

    def soltar_rolagem(self):
        self.ir_ao_fim()
        self.seguir_fim = False
        self.prazo = 0
        return GLib.SOURCE_REMOVE

    def ao_mudar_tamanho(self, _posicao):
        # O GTK mede o texto aos poucos: a cada medida nova, volta para o fim. O ajuste
        # fica para depois da medição, porque durante ela o GTK o desfaz.
        if self.seguir_fim and not self.ajuste_pendente:
            self.ajuste_pendente = True
            GLib.idle_add(self.ir_ao_fim)

    def ir_ao_fim(self):
        self.ajuste_pendente = False
        if self.seguir_fim:
            self.posicao.set_value(self.posicao.get_upper() - self.posicao.get_page_size())
        return GLib.SOURCE_REMOVE


class JanelaDeModelos(Adw.Window):
    """Modelos instalados, com o tamanho em disco e a opção de apagar."""

    def __init__(self, principal):
        super().__init__(
            title="Modelos instalados",
            transient_for=principal,
            modal=True,
            default_width=480,
            default_height=520,
        )
        self.principal = principal
        self.linhas = []
        self.apagando = set()
        self.grupo = Adw.PreferencesGroup(description="Carregando…")
        pagina = Adw.PreferencesPage()
        pagina.add(self.grupo)
        self.avisos = Adw.ToastOverlay(child=pagina)
        conteudo = Adw.ToolbarView(content=self.avisos)
        conteudo.add_top_bar(Adw.HeaderBar())
        self.set_content(conteudo)
        fechar_com_esc(self)
        self.carregar()

    def carregar(self):
        chamar_api("/api/tags", None, self.ao_carregar)

    def ao_carregar(self, resposta, erro):
        if erro:
            # A descrição interpreta marcação, e o erro pode conter "<" e "&".
            mensagem = f"Não foi possível listar os modelos: {erro}"
            self.grupo.set_description(GLib.markup_escape_text(mensagem))
            return
        modelos = sorted(resposta.get("models") or [], key=lambda modelo: -modelo.get("size", 0))
        self.grupo.set_description("" if modelos else "Nenhum modelo instalado.")
        for linha in self.linhas:
            self.grupo.remove(linha)
        self.linhas = [self.criar_linha(modelo) for modelo in modelos]
        for linha in self.linhas:
            self.grupo.add(linha)

    def criar_linha(self, modelo):
        nome = modelo["name"]
        parametros = (modelo.get("details") or {}).get("parameter_size")
        subtitulo = f"{em_gb(modelo.get('size', 0))} em disco"
        if parametros:
            subtitulo += f" · {parametros} de parâmetros"
        botao = Gtk.Button(
            icon_name="user-trash-symbolic",
            valign=Gtk.Align.CENTER,
            tooltip_text="Apagar do disco",
            sensitive=nome not in self.apagando,
        )
        botao.add_css_class("flat")
        botao.connect("clicked", lambda _botao: self.confirmar(modelo))
        linha = Adw.ActionRow(title=nome, subtitle=subtitulo, use_markup=False)
        linha.add_suffix(botao)
        linha.botao = botao
        return linha

    def confirmar(self, modelo):
        nome = modelo["name"]
        if nome in {carregado["name"] for carregado in self.principal.modelos or []}:
            self.avisar("O modelo está na memória. Libere-o antes de apagar.")
            return
        dialogo = Adw.AlertDialog(
            heading="Apagar o modelo?",
            body=(
                f"{nome} ({em_gb(modelo.get('size', 0))}) será apagado do disco. Não dá para desfazer: "
                "para usar de novo, será preciso baixar ou criar o modelo outra vez.\n\n"
                "O espaço liberado pode ser menor se outro modelo usar os mesmos arquivos."
            ),
            default_response="cancelar",
            close_response="cancelar",
        )
        dialogo.add_response("cancelar", "Cancelar")
        dialogo.add_response("apagar", "Apagar")
        dialogo.set_response_appearance("apagar", Adw.ResponseAppearance.DESTRUCTIVE)
        dialogo.connect(
            "response", lambda _dialogo, resposta: resposta == "apagar" and self.apagar(nome)
        )
        dialogo.present(self)

    def apagar(self, nome):
        self.apagando.add(nome)
        for linha in self.linhas:
            if linha.get_title() == nome:
                linha.botao.set_sensitive(False)

        def concluir(_resposta, erro):
            self.apagando.discard(nome)
            self.avisar(f"Não foi possível apagar {nome}: {erro}" if erro else f"{nome} foi apagado.")
            self.carregar()

        chamar_api("/api/delete", {"model": nome}, concluir, metodo="DELETE")

    def avisar(self, mensagem):
        self.avisos.add_toast(Adw.Toast(title=mensagem, use_markup=False, timeout=5))


class Lista(Adw.ComboRow):
    """Linha de escolha com itens (nome, valor) e aviso só quando é a pessoa que troca."""

    def __init__(self, titulo, ao_trocar=None):
        super().__init__(title=titulo, sensitive=False)
        self.itens = []
        self.ao_trocar = ao_trocar
        self.preenchendo = False
        self.connect("notify::selected", self.avisar_troca)

    def avisar_troca(self, *_):
        if self.ao_trocar and not self.preenchendo:
            self.ao_trocar()

    def preencher(self, itens, atual=None):
        self.preenchendo = True
        self.itens = itens
        self.set_model(Gtk.StringList.new([nome for nome, _ in itens]))
        valores = [valor for _, valor in itens]
        self.set_selected(valores.index(atual) if atual in valores else 0)
        self.set_sensitive(len(itens) > 1)
        self.preenchendo = False

    def valor(self):
        posicao = self.get_selected()
        return self.itens[posicao][1] if posicao < len(self.itens) else None


class JanelaDeAgente(Adw.Window):
    """Escolhe o agente de código e como abri-lo no terminal."""

    def __init__(self, principal):
        super().__init__(
            title="Abrir agente",
            transient_for=principal,
            modal=True,
            default_width=580,
            default_height=640,
        )
        self.salvas = ler_escolhas()
        self.pasta = str(Path.home())
        self.contexto = None
        self.niveis = {}  # modelo da conta: níveis
        self.consulta = 0  # descarta respostas de escolhas que já mudaram

        self.lista_agentes = Lista("Agente", self.trocar_agente)
        self.lista_origens = Lista("Modelos", self.trocar_origem)
        self.lista_modelos = Lista("Modelo", self.trocar_modelo)
        self.lista_niveis = Lista("Raciocínio")
        self.lista_permissoes = Lista("Permissões", self.explicar)
        self.lista_sessoes = Lista("Conversa", self.explicar)
        self.linha_pasta = Adw.ActionRow(title="Pasta", activatable=True, use_markup=False)
        self.linha_pasta.add_suffix(Gtk.Image(icon_name="folder-open-symbolic"))
        self.linha_pasta.connect("activated", self.escolher_pasta)
        grupo = Adw.PreferencesGroup()
        for linha in (
            self.lista_agentes,
            self.lista_origens,
            self.lista_modelos,
            self.lista_niveis,
            self.lista_permissoes,
            self.lista_sessoes,
            self.linha_pasta,
        ):
            grupo.add(linha)

        self.destino = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        self.botao = Gtk.Button(label="Abrir", halign=Gtk.Align.CENTER, sensitive=False)
        self.botao.add_css_class("pill")
        self.botao.add_css_class("suggested-action")
        self.botao.connect("clicked", self.abrir)
        final = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        final.append(self.destino)
        final.append(self.botao)
        grupo_final = Adw.PreferencesGroup()
        grupo_final.add(final)

        pagina = Adw.PreferencesPage()
        pagina.add(grupo)
        pagina.add(grupo_final)
        self.avisos = Adw.ToastOverlay(child=pagina)
        conteudo = Adw.ToolbarView(content=self.avisos)
        conteudo.add_top_bar(Adw.HeaderBar())
        self.set_content(conteudo)
        fechar_com_esc(self)

        instalados = agentes.instalados()
        if instalados:
            nomes = [(agentes.NOMES[agente], agente) for agente in instalados]
            self.lista_agentes.preencher(nomes, self.salvas["agente"])
            self.trocar_agente()
        else:
            self.destino.set_text(f"Nenhum agente instalado ({', '.join(agentes.NOMES.values())}).")

    def opcoes(self):
        """O que foi salvo para o agente escolhido."""
        return self.salvas["opcoes"].get(self.lista_agentes.valor(), {})

    def trocar_agente(self):
        agente, opcoes = self.lista_agentes.valor(), self.opcoes()
        if Path(opcoes.get("pasta") or "").is_dir() and opcoes.get("pasta"):
            self.pasta = opcoes["pasta"]
        self.linha_pasta.set_subtitle(self.pasta)
        origens = [("Do Ollama (local)", "ollama")]
        if agente in agentes.EMPRESAS:
            origens.append((f"Da conta, na {agentes.EMPRESAS[agente]}", "conta"))
        self.lista_origens.preencher(origens, opcoes.get("origem"))
        sessoes = [(nome, valor) for valor, nome, _ in agentes.SESSOES[agente]]
        self.lista_sessoes.preencher(sessoes, opcoes.get("sessao"))
        self.mostrar_permissoes(opcoes.get("permissao"))
        self.carregar_modelos()

    def trocar_origem(self):
        self.mostrar_permissoes(self.lista_permissoes.valor())
        self.carregar_modelos()

    def mostrar_permissoes(self, atual):
        agente, origem = self.lista_agentes.valor(), self.lista_origens.valor()
        permissoes = [(nome, valor) for valor, nome, _ in agentes.listar_permissoes(agente, origem)]
        self.lista_permissoes.preencher(permissoes, atual)
        self.explicar()

    def nova_consulta(self):
        """Bloqueia a abertura até a resposta e devolve o número que a identifica."""
        self.consulta += 1
        self.contexto = None
        self.botao.set_sensitive(False)
        self.lista_niveis.set_sensitive(False)
        self.destino.set_text("")
        return self.consulta

    def carregar_modelos(self):
        consulta = self.nova_consulta()
        self.lista_modelos.set_sensitive(False)
        if self.lista_origens.valor() == "ollama":

            def ao_listar(resposta, erro):
                if consulta != self.consulta:
                    return
                nomes = sorted(modelo["name"] for modelo in (resposta or {}).get("models") or [])
                if nomes:
                    self.mostrar_modelos([(nome, nome) for nome in nomes])
                elif erro:
                    self.destino.set_text("O Ollama não respondeu. Inicie-o para usar os modelos locais.")
                else:
                    self.destino.set_text("Nenhum modelo instalado no Ollama.")

            chamar_api("/api/tags", None, ao_listar)
        elif self.lista_agentes.valor() == "claude":
            self.mostrar_modelos_da_conta(agentes.modelos_da_conta_claude())
        else:

            def ao_consultar(_ok, saida, _erro):
                if consulta == self.consulta:
                    self.mostrar_modelos_da_conta(agentes.modelos_da_conta_codex(saida))

            executar(["codex", "debug", "models"], ao_consultar)

    def mostrar_modelos_da_conta(self, modelos):
        self.niveis = {valor: niveis for _, valor, niveis in modelos}
        self.mostrar_modelos([(nome, valor) for nome, valor, _ in modelos])

    def mostrar_modelos(self, itens):
        self.lista_modelos.preencher(itens, self.opcoes().get("modelo"))
        self.trocar_modelo()

    def trocar_modelo(self):
        consulta = self.nova_consulta()
        agente, modelo = self.lista_agentes.valor(), self.lista_modelos.valor()
        if self.lista_origens.valor() == "conta":
            self.mostrar_niveis(self.niveis[modelo])
            return

        def ao_detalhar(resposta, _erro):
            if consulta == self.consulta:
                self.contexto = agentes.contexto_do_ollama(resposta or {})
                self.mostrar_niveis(agentes.niveis_do_ollama(resposta or {}, agente))

        chamar_api("/api/show", {"model": modelo}, ao_detalhar)

    def mostrar_niveis(self, niveis):
        agente, origem = self.lista_agentes.valor(), self.lista_origens.valor()
        self.lista_niveis.preencher(niveis, self.opcoes().get("nivel"))
        self.destino.set_text(agentes.avisar_destino(agente, origem, self.contexto))
        self.botao.set_sensitive(True)

    def explicar(self):
        agente = self.lista_agentes.valor()
        for lista, textos in (
            (self.lista_permissoes, agentes.PERMISSOES[agente]),
            (self.lista_sessoes, agentes.SESSOES[agente]),
        ):
            explicacao = next((texto for valor, _, texto in textos if valor == lista.valor()), "")
            lista.set_subtitle(explicacao)

    def escolher_pasta(self, _linha):
        dialogo = Gtk.FileDialog(
            title="Pasta do projeto", initial_folder=Gio.File.new_for_path(self.pasta)
        )
        dialogo.select_folder(self, None, self.ao_escolher_pasta)

    def ao_escolher_pasta(self, dialogo, resultado):
        try:
            pasta = dialogo.select_folder_finish(resultado).get_path()
        except GLib.Error:
            return  # cancelado
        if pasta:
            self.pasta = pasta
            self.linha_pasta.set_subtitle(pasta)

    def abrir(self, _botao):
        agente = self.lista_agentes.valor()
        opcoes = {
            "origem": self.lista_origens.valor(),
            "modelo": self.lista_modelos.valor(),
            "nivel": self.lista_niveis.valor(),
            "contexto": self.contexto,
            "permissao": self.lista_permissoes.valor(),
            "sessao": self.lista_sessoes.valor(),
            "pasta": self.pasta,
        }
        self.salvas["agente"] = agente
        self.salvas["opcoes"][agente] = opcoes
        try:
            ESCOLHAS.parent.mkdir(parents=True, exist_ok=True)
            ESCOLHAS.write_text(json.dumps(self.salvas, ensure_ascii=False, indent=2) + "\n")
        except OSError as falha:
            self.avisar(f"Não foi possível salvar as escolhas: {falha}")
            return
        erro = abrir_terminal({**opcoes, "agente": agente})
        if erro:
            self.avisar(erro)
        else:
            self.close()

    def avisar(self, mensagem):
        self.avisos.add_toast(Adw.Toast(title=mensagem, use_markup=False, timeout=5))


class Janela(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Ollama", default_width=360, default_height=880)
        self.estado = None
        self.ocupado = False  # há um start/stop em andamento
        self.consultando = False
        self.consultando_modelos = False
        self.modelos = None  # None: ainda não se sabe o que está carregado
        self.linhas = {}  # nome do modelo: (linha, botão de liberar)
        self.liberando = set()  # pedidos de liberação em andamento

        self.botao = Gtk.Button(sensitive=False)
        self.botao.add_css_class("pill")
        self.botao.connect("clicked", self.alternar)

        self.botao_reiniciar = Gtk.Button(label="Reiniciar", visible=False)
        self.botao_reiniciar.add_css_class("pill")
        self.botao_reiniciar.connect("clicked", lambda _botao: self.interromper("restart"))

        botoes = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        botoes.append(self.botao)
        botoes.append(self.botao_reiniciar)

        self.chave = Adw.SwitchRow(title="Ligar junto com o computador", sensitive=False)
        self.sinal_da_chave = self.chave.connect("notify::active", self.ao_mudar_chave)

        self.linha_logs = Adw.ActionRow(title="Ver logs", activatable=True)
        self.linha_logs.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.linha_logs.connect("activated", lambda _linha: JanelaDeLogs(self).present())

        self.linha_modelos = Adw.ActionRow(
            title="Modelos instalados", activatable=True, sensitive=False
        )
        self.linha_modelos.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.linha_modelos.connect("activated", lambda _linha: JanelaDeModelos(self).present())

        # Sempre disponível: com o modelo da conta, o agente não depende do Ollama.
        self.linha_agente = Adw.ActionRow(title="Abrir agente", activatable=True)
        self.linha_agente.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        self.linha_agente.connect("activated", lambda _linha: JanelaDeAgente(self).present())

        self.gpu = achar_gpu()
        self.barra_carga = Gtk.ProgressBar(valign=Gtk.Align.CENTER, width_request=120)
        self.linha_carga = Adw.ActionRow(title="Carga")
        self.linha_carga.add_suffix(self.barra_carga)
        self.barra_memoria = Gtk.ProgressBar(valign=Gtk.Align.CENTER, width_request=120)
        self.linha_memoria = Adw.ActionRow(title="Memória")
        self.linha_memoria.add_suffix(self.barra_memoria)
        self.grupo_gpu = Adw.PreferencesGroup(title="GPU")
        self.grupo_gpu.add(self.linha_carga)
        self.grupo_gpu.add(self.linha_memoria)

        grupo_servico = Adw.PreferencesGroup(title="Serviço")
        grupo_servico.add(self.chave)
        grupo_servico.add(self.linha_modelos)
        grupo_servico.add(self.linha_logs)
        grupo_servico.add(self.linha_agente)

        self.grupo = Adw.PreferencesGroup(title="Modelos na memória", visible=False)

        caixa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=24)
        caixa.append(botoes)
        caixa.append(grupo_servico)
        caixa.append(self.grupo_gpu)
        caixa.append(self.grupo)

        self.pagina = Adw.StatusPage(child=caixa)
        self.pagina.add_css_class("compact")
        self.avisos = Adw.ToastOverlay(child=self.pagina)

        conteudo = Adw.ToolbarView(content=self.avisos)
        conteudo.add_top_bar(Adw.HeaderBar())
        self.set_content(conteudo)

        self.mostrar("")
        self.atualizar()
        self.temporizador = GLib.timeout_add_seconds(INTERVALO_SEGUNDOS, self.atualizar)
        self.connect("close-request", self.ao_fechar)

    def ao_fechar(self, _janela):
        GLib.source_remove(self.temporizador)
        return False

    def atualizar(self):
        self.consultar()
        self.mostrar_gpu()
        return GLib.SOURCE_CONTINUE

    def mostrar_gpu(self):
        carga = usada = total = None
        if self.gpu:
            carga = ler_numero(self.gpu / "gpu_busy_percent")
            usada = ler_numero(self.gpu / "mem_info_vram_used")
            total = ler_numero(self.gpu / "mem_info_vram_total")
        self.linha_carga.set_visible(carga is not None)
        self.linha_memoria.set_visible(usada is not None and bool(total))
        self.grupo_gpu.set_visible(self.linha_carga.get_visible() or self.linha_memoria.get_visible())
        if self.linha_carga.get_visible():
            self.linha_carga.set_subtitle(f"{carga}%")
            self.barra_carga.set_fraction(min(carga / 100, 1))
        if self.linha_memoria.get_visible():
            self.linha_memoria.set_subtitle(f"{em_gb(usada)} de {em_gb(total)}")
            self.barra_memoria.set_fraction(min(usada / total, 1))

    def consultar(self):
        if not self.ocupado and not self.consultando:
            self.consultando = True
            propriedades = "--property=ActiveState,UnitFileState"
            executar(SYSTEMCTL + ["show", propriedades, SERVICO], self.ao_consultar)

    def ao_consultar(self, _ok, saida, _erro):
        self.consultando = False
        if not self.ocupado:
            dados = dict(linha.split("=", 1) for linha in saida.splitlines() if "=" in linha)
            self.mostrar(dados.get("ActiveState", ""))
            self.mostrar_chave(dados.get("UnitFileState", ""))
            self.consultar_modelos()

    def mostrar_chave(self, situacao):
        # Bloqueia o sinal: aqui a chave só reflete o systemd, não é um clique.
        self.chave.handler_block(self.sinal_da_chave)
        self.chave.set_active(situacao == "enabled")
        self.chave.handler_unblock(self.sinal_da_chave)
        self.chave.set_sensitive(situacao in ("enabled", "disabled"))

    def ao_mudar_chave(self, chave, _propriedade):
        self.ocupado = True
        self.mostrar(self.estado)
        acao = "enable" if chave.get_active() else "disable"
        executar(SYSTEMCTL + [acao, SERVICO], self.ao_concluir)

    def consultar_modelos(self):
        if self.estado == "active" and not self.consultando_modelos:
            self.consultando_modelos = True
            chamar_api("/api/ps", None, self.ao_consultar_modelos)

    def ao_consultar_modelos(self, resposta, _erro):
        self.consultando_modelos = False
        if self.estado == "active":  # o serviço pode ter parado durante a consulta
            self.mostrar_modelos(None if resposta is None else resposta.get("models") or [])

    def mostrar_modelos(self, modelos):
        self.modelos = modelos
        ativo = self.estado == "active"
        self.grupo.set_visible(ativo)
        if modelos is None:
            self.grupo.set_description("Aguardando a resposta do Ollama…")
        else:
            self.grupo.set_description("" if modelos else "Nenhum modelo carregado.")

        atuais = {modelo["name"]: modelo for modelo in modelos or []}
        for nome in self.linhas.keys() - atuais.keys():
            self.grupo.remove(self.linhas.pop(nome)[0])
        for nome, modelo in atuais.items():
            if nome not in self.linhas:
                self.linhas[nome] = self.criar_linha(nome)
            linha, botao = self.linhas[nome]
            linha.set_subtitle(f"{descrever_memoria(modelo)} · {descrever_prazo(modelo)}")
            botao.set_sensitive(nome not in self.liberando)

    def criar_linha(self, nome):
        botao = Gtk.Button(
            label="Liberar",
            valign=Gtk.Align.CENTER,
            tooltip_text="Tira o modelo da memória sem parar o Ollama",
        )
        botao.connect("clicked", lambda _botao: self.liberar(nome))
        linha = Adw.ActionRow(title=nome, use_markup=False)
        linha.add_suffix(botao)
        self.grupo.add(linha)
        return linha, botao

    def liberar(self, nome):
        self.liberando.add(nome)
        self.linhas[nome][1].set_sensitive(False)

        def concluir(_resposta, erro):
            self.liberando.discard(nome)
            if erro:
                self.avisar(f"Não foi possível liberar {nome}: {erro}")
            else:
                # Com uma resposta em andamento, o Ollama só libera quando ela termina.
                self.avisar("Liberação pedida: o modelo sai quando não estiver em uso.")
            self.consultar_modelos()

        chamar_api("/api/generate", {"model": nome, "keep_alive": 0}, concluir)

    def avisar(self, mensagem):
        self.avisos.add_toast(Adw.Toast(title=mensagem, use_markup=False, timeout=5))

    def mostrar(self, estado):
        self.estado = estado
        if estado != "active":
            self.mostrar_modelos(None)
        titulo, descricao = ESTADOS.get(estado, DESCONHECIDO)
        self.pagina.set_title(titulo)
        self.pagina.set_description(descricao)

        # "activating" também pode ser parado: é o estado de um serviço que reinicia sem parar.
        parar = estado in ("active", "activating", "reiniciando")
        self.botao.set_label("Parar" if parar else "Iniciar")
        self.botao.remove_css_class("suggested-action" if parar else "destructive-action")
        self.botao.add_css_class("destructive-action" if parar else "suggested-action")
        self.botao.set_sensitive(
            not self.ocupado and estado in ("active", "activating", "inactive", "failed")
        )
        self.botao_reiniciar.set_visible(estado in ("active", "reiniciando"))
        self.botao_reiniciar.set_sensitive(not self.ocupado)
        self.linha_modelos.set_sensitive(estado == "active" and not self.ocupado)
        if self.ocupado:
            self.chave.set_sensitive(False)

    def alternar(self, _botao):
        if self.estado in ("active", "activating"):
            self.interromper("stop")
        else:
            self.executar_acao("start")

    def interromper(self, acao):
        """Para ou reinicia, confirmando antes se isso puder cortar uma resposta."""
        if self.estado == "active" and self.modelos != []:
            self.confirmar(acao)
        else:
            self.executar_acao(acao)

    def confirmar(self, acao):
        if self.modelos:
            nomes = ", ".join(modelo["name"] for modelo in self.modelos)
            corpo = f"Na memória: {nomes}. Se houver uma resposta em andamento, ela será interrompida."
        else:
            corpo = "Não foi possível saber se há modelos em uso. Uma resposta em andamento seria interrompida."
        verbo = "Parar" if acao == "stop" else "Reiniciar"
        dialogo = Adw.AlertDialog(
            heading=f"{verbo} o Ollama?",
            body=corpo,
            default_response="cancelar",
            close_response="cancelar",
        )
        dialogo.add_response("cancelar", "Cancelar")
        dialogo.add_response(acao, verbo)
        dialogo.set_response_appearance(acao, Adw.ResponseAppearance.DESTRUCTIVE)
        dialogo.connect("response", self.ao_confirmar)
        dialogo.present(self)

    def ao_confirmar(self, _dialogo, resposta):
        if resposta != "cancelar" and not self.ocupado:
            self.executar_acao(resposta)

    def executar_acao(self, acao):
        self.ocupado = True
        transicao = {"start": "activating", "stop": "deactivating", "restart": "reiniciando"}
        self.mostrar(transicao[acao])
        executar(SYSTEMCTL + [acao, SERVICO], self.ao_concluir)

    def ao_concluir(self, ok, _saida, erro):
        self.ocupado = False
        if not ok:
            self.avisar(erro.splitlines()[0] if erro else "O comando não foi concluído.")
        self.consultar()


class Aplicativo(Adw.Application):
    def __init__(self):
        super().__init__(application_id="io.github.marcelofabianov.OllamaMonitor")

    def do_activate(self):
        (self.get_active_window() or Janela(self)).present()


if __name__ == "__main__":
    agentes.completar_path()
    if "--entrar-no-agente" in sys.argv:
        entrar_no_agente()
    # Ação do ícone no menu: repete a última abertura. Sem escolha ou com erro, abre a janela.
    ultima = ultima_abertura() if "--agente" in sys.argv else None
    if ultima and not abrir_terminal(ultima):
        sys.exit()
    sys.exit(Aplicativo().run(sys.argv[:1]))
