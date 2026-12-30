<p align="center"><img src="assets/icon.svg" width="96" alt=""></p>

# Tropeiro

Janela simples para GNOME que controla o [Ollama](https://ollama.com) do seu computador e abre agentes de código. O nome vem de quem conduz a tropa.

<p align="center"><img src="_docs/imagens/principal.png" width="320" alt="Janela principal, com o serviço em execução, o uso da GPU e dois modelos na memória"></p>

Para aprender a usar, veja o **[guia com imagens](GUIA.md)**.

## O que faz

- **Serviço:** inicia, para e reinicia o Ollama, e define se ele liga junto com o computador.
- **Memória:** mostra os modelos carregados e libera a memória de um deles sem parar o Ollama.
- **Disco:** lista os modelos instalados e apaga os que você não usa mais.
- **Instalar:** mostra a biblioteca do Ollama em uma tabela, com busca, favoritos e uma nota de 0 a 5 para o seu computador, e instala a versão que você escolher.
- **GPU:** mostra a carga e a memória da placa de vídeo, atualizadas a cada 2 segundos.
- **Logs:** abre as últimas linhas do log do serviço.
- **Agentes de código:** abre o [opencode](https://opencode.ai), o [Claude Code](https://code.claude.com) ou o [Codex](https://github.com/openai/codex) no terminal, no [Herdr](https://herdr.dev) ou no Orca, com o modelo, o esforço, as permissões e as pastas que você escolher. O Claude Code e o Codex usam modelos do Ollama ou da sua conta. As escolhas podem virar perfis, abertos com um clique.

Antes de interromper uma resposta ou apagar um modelo, ele pede confirmação.

## Requisitos

- Linux com systemd e o Ollama instalado como serviço do sistema (`ollama.service`), na porta padrão (11434)
- Python 3.13 ou mais novo, PyGObject, GTK 4 e libadwaita 1.5 ou mais nova
- Para ver o uso da GPU: placa AMD com o driver `amdgpu`. Sem ela, essa parte não aparece
- Para abrir agentes: ao menos um deles instalado e um lugar para abri-lo: Tilix, Ghostty, Ptyxis, Herdr ou Orca. O Herdr precisa de um dos três terminais

Foi desenvolvido e testado no Fedora 42 com GNOME.

## Como abrir

```bash
make install   # adiciona o Tropeiro ao menu do GNOME
make run       # abre a janela sem instalar
```

O atalho aponta para a pasta do projeto. Se ela mudar de lugar, rode `make install` de novo.

## Como funciona

O aplicativo não abre porta nem roda em segundo plano.

| Parte | De onde vem |
|---|---|
| Estado, iniciar, parar e inicialização | `systemctl`, com a senha pedida pelo próprio sistema |
| Modelos | API local do Ollama, em `127.0.0.1:11434` |
| Modelos para instalar | Páginas públicas de `ollama.com/library`; o download é feito pelo Ollama |
| GPU | Arquivos do kernel em `/sys/class/drm` |
| Memória do computador | `/proc/meminfo` |
| Logs | `journalctl` |

Perfis, favoritos, escolhas dos agentes, pastas recentes e a cópia da lista de modelos ficam em um banco SQLite, em `~/.local/share/tropeiro/tropeiro.db`. O aplicativo só acessa a internet para ler a lista: ao abrir a tabela, no máximo uma vez por dia, ao pedir para atualizar e ao ver as versões de um modelo. As configurações do opencode, do Claude Code e do Codex não são alteradas.

## Desenvolvimento

```bash
make setup         # instala as ferramentas em .venv e liga os hooks do Git
make check         # formatação, lint, todos os testes e cobertura
make screenshots   # refaz as imagens do guia
```

Precisa de `uv`, `shellcheck` e `gitleaks`. `make help` mostra os outros comandos.

Os testes usam um serviço temporário do usuário e uma API falsa. Os agentes instalados rodam com configuração isolada e sem usar a sua conta. Do Ollama real, só leem o estado, os modelos e os logs. Janelas aparecem na tela por alguns segundos.

| Documento | O que tem |
|---|---|
| [Funcionalidades](_docs/features/README.md) | Tudo o que o aplicativo faz, por área |
| [AGENTS.md](AGENTS.md) | Estrutura e regras do código |
| [Pilares](_docs/desenvolvimento/pilares.md) | O que vence quando dois princípios entram em conflito |
| [Ferramentas](_docs/desenvolvimento/ferramentas.md) | O que cada verificação faz e o que fazer quando reprova |
| [Decisões](_docs/adr/) | Por que o projeto é organizado assim |
| [CHANGELOG.md](CHANGELOG.md) | O que mudou em cada versão |
| [ONDAS.md](ONDAS.md) | Histórico e próximas funcionalidades |
