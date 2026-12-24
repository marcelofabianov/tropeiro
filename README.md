<p align="center"><img src="icone.svg" width="96" alt=""></p>

# Ollama Monitor

Janela simples para GNOME que controla o [Ollama](https://ollama.com) do seu computador, sem precisar do terminal.

<p align="center"><img src="docs/imagens/principal.png" width="320" alt="Janela principal, com o serviço em execução, o uso da GPU e dois modelos na memória"></p>

Para aprender a usar, veja o **[guia com imagens](GUIA.md)**.

## O que faz

- **Serviço:** inicia, para e reinicia o Ollama, e define se ele liga junto com o computador.
- **Memória:** mostra os modelos carregados e libera a memória de um deles sem parar o Ollama.
- **Disco:** lista os modelos instalados e apaga os que você não usa mais.
- **GPU:** mostra a carga e a memória da placa de vídeo, atualizadas a cada 2 segundos.
- **Logs:** abre as últimas linhas do log do serviço.
- **Agentes de código:** abre o [opencode](https://opencode.ai), o [Claude Code](https://code.claude.com) ou o [Codex](https://github.com/openai/codex) no terminal, com o modelo, o esforço, as permissões e a pasta que você escolher. O Claude Code e o Codex usam modelos do Ollama ou da sua conta.

Antes de interromper uma resposta ou apagar um modelo, ele pede confirmação.

## Requisitos

- Linux com systemd e o Ollama instalado como serviço do sistema (`ollama.service`), na porta padrão (11434)
- Python 3.11 ou mais novo, PyGObject, GTK 4 e libadwaita 1.5 ou mais nova
- Para ver o uso da GPU: placa AMD com o driver `amdgpu`. Sem ela, essa parte não aparece
- Para abrir agentes: ao menos um deles instalado e um destes terminais: Tilix, Ghostty ou Ptyxis

Foi desenvolvido e testado no Fedora 42 com GNOME.

## Como abrir

```bash
./ollama_monitor.py           # abre a janela
./ollama_monitor.py --agente  # repete a última abertura de agente
```

Para ter o aplicativo no menu do GNOME, crie `~/.local/share/applications/io.github.marcelofabianov.OllamaMonitor.desktop` com o conteúdo abaixo, trocando `/caminho` pela pasta do projeto:

```ini
[Desktop Entry]
Type=Application
Name=Ollama Monitor
Comment=Iniciar e parar o Ollama
Exec=/usr/bin/python3 /caminho/ollama_monitor.py
Icon=/caminho/icone.svg
Terminal=false
Categories=Utility;
Actions=agente;

[Desktop Action agente]
Name=Abrir o último agente
Exec=/usr/bin/python3 /caminho/ollama_monitor.py --agente
```

## Como funciona

A janela fica em `ollama_monitor.py`, e o comando de cada agente é montado em `agentes.py`. O aplicativo não abre porta nem roda em segundo plano.

| Parte | De onde vem |
|---|---|
| Estado, iniciar, parar e inicialização | `systemctl`, com a senha pedida pelo próprio sistema |
| Modelos | API local do Ollama, em `127.0.0.1:11434` |
| GPU | Arquivos do kernel em `/sys/class/drm` |
| Logs | `journalctl` |

As escolhas dos agentes ficam em `~/.config/ollama-monitor/agente.json`. As configurações do opencode, do Claude Code e do Codex não são alteradas.

## Desenvolvimento

```bash
testes/rodar.sh                    # roda todos os testes
python3 -B docs/gerar_imagens.py   # refaz as imagens do guia
```

Os testes usam serviços temporários do usuário e uma API falsa. Os agentes instalados rodam com configuração isolada e sem usar a sua conta. Do Ollama real, só leem o estado, os modelos e os logs. Janelas aparecem na tela por alguns segundos.

O histórico das funcionalidades está em [ONDAS.md](ONDAS.md).
