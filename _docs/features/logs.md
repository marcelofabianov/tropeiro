# Logs

Abre os registros do serviço em uma janela. [Como usar](../../GUIA.md#ver-os-logs).

| Funcionalidade | Como se comporta |
|---|---|
| Ver logs | Até 200 linhas recentes, já no fim do texto |
| Atualizar | Lê de novo, pela seta circular |

## Regras

- As consultas do próprio Tropeiro (`/api/ps`) não aparecem.
- Se a leitura falhar, a janela mostra o motivo.

## No código

`infrastructure/journal.py` e `ui/log_window.py`. Testes em `tests/integration/test_log.py`.
