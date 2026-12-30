# Menu e dados

## Menu do GNOME

| Funcionalidade | Como se comporta |
|---|---|
| Atalho | Criado por `make install`. Aponta para a pasta do projeto |
| Abrir o último agente | Pelo botão direito no ícone, repete a última abertura |
| Abrir um perfil | Pelo botão direito no ícone. A lista acompanha os perfis salvos |

Se o agente não puder abrir, a janela principal aparece com o motivo.

## Linha de comando

O menu usa estas opções de `scripts/tropeiro`:

| Opção | O que faz |
|---|---|
| Nenhuma | Abre a janela |
| `--open-last-agent` | Repete a última abertura |
| `--open-profile <número>` | Abre um perfil |
| `--install-shortcut` | Cria o atalho e mostra o caminho dele |
| `--enter-agent <escolha>` | Uso interno: roda dentro do terminal e vira o agente |

## Dados

Ficam só no computador, em `~/.local/share/tropeiro/tropeiro.db`:

- escolhas de cada agente e pastas recentes;
- perfis;
- favoritos, filtro da tabela e a cópia da lista de modelos.

## Regras

- Um banco danificado é guardado com o final `.damaged`, e outro é criado.
- Sem uma pasta em que possa gravar, as escolhas valem até fechar o aplicativo.
- O formato do banco só muda por migração, sem perder o que estava salvo.
- O Tropeiro acessa a internet só para ler `ollama.com`. Não abre porta nem roda em segundo plano.

## No código

`app.py`, `infrastructure/shortcut.py`, `infrastructure/database.py`, `infrastructure/choice_store.py` e `ui/application.py`. Testes em `tests/integration/test_database.py` e `tests/integration/test_profiles.py`.
