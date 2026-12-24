# Ferramentas e verificações

As versões das ferramentas em Python ficam em `pyproject.toml` e `uv.lock`. Elas servem só ao desenvolvimento: o aplicativo usa apenas o que vem do Fedora.

| Ferramenta | Para quê | Se reprovar |
|---|---|---|
| `ruff` | Formatação, imports, complexidade e números mágicos | `make fmt` corrige a maior parte |
| `pytest` | Os três grupos de teste | Rode só o arquivo: `.venv/bin/pytest tests/unit/test_launch.py` |
| `coverage` | Cobertura mínima de 80% | O relatório mostra as linhas sem teste |
| `shellcheck` | Erros nos scripts | Siga o código `SC` informado |
| `uv` | Cria o `.venv` com as versões travadas | `make setup` |

O `.venv` enxerga os pacotes do sistema porque o PyGObject vem do Fedora.

## Testes em paralelo

`scripts/test.sh` divide um grupo em partes e as roda ao mesmo tempo. Cada parte tem o próprio serviço temporário e a própria API falsa. No `e2e`, cada arquivo fica inteiro numa parte, porque mais de quatro cópias do opencode ao mesmo tempo demoram demais para abrir.
