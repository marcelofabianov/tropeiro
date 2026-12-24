# Ferramentas e verificações

As versões das ferramentas em Python ficam em `pyproject.toml` e `uv.lock`. Elas servem só ao desenvolvimento: o aplicativo usa apenas o que vem do Fedora.

| Ferramenta | Para quê | Se reprovar |
|---|---|---|
| `ruff` | Formatação, imports, complexidade e números mágicos | `make fmt` corrige a maior parte |
| `pytest` | Os três grupos de teste | Rode só o arquivo: `.venv/bin/pytest tests/unit/test_launch.py` |
| `coverage` | Cobertura mínima de 80% | O relatório mostra as linhas sem teste |
| `shellcheck` | Erros nos scripts e nos hooks | Siga o código `SC` informado |
| `gitleaks` | Segredos em commits | Tire o segredo do commit e troque-o, porque ele já vazou |
| `uv` | Cria o `.venv` com as versões travadas | `make setup` |

O `.venv` enxerga os pacotes do sistema porque o PyGObject vem do Fedora.

## Hooks do Git

`make setup` liga os hooks de `.githooks/`.

| Hook | O que verifica |
|---|---|
| `pre-commit` | Branch de trabalho do Git Flow (`feature/`, `hotfix/` ou `release/`), segredos, lint e testes `unit` |
| `commit-msg` | Conventional Commits, exceto na mensagem de um merge, e nenhuma autoria atribuída a uma IA |
| `pre-push` | Segredos e `make check` |

## Testes em paralelo

`scripts/test.sh` divide um grupo em partes e as roda ao mesmo tempo. Cada parte tem o próprio serviço temporário e a própria API falsa. No `e2e`, cada arquivo fica inteiro numa parte, porque mais de quatro cópias do opencode ao mesmo tempo demoram demais para abrir.
