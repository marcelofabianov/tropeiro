# Serviço

Controla o `ollama.service` pela janela principal. [Como usar](../../GUIA.md#ligar-e-desligar-o-ollama).

| Funcionalidade | Como se comporta |
|---|---|
| Estado | Em execução, parado, falhou ou em transição, lido a cada 2 segundos |
| Iniciar e parar | Um botão só, que muda conforme o estado. Também para um serviço preso em "iniciando" |
| Reiniciar | Aparece com o serviço em execução |
| Ligar junto com o computador | Ativa ou desativa a inicialização, sem ligar nem desligar na hora |

## Regras

- Parar e reiniciar pedem confirmação quando há modelo na memória, download em andamento ou quando não dá para saber.
- A senha é pedida pelo sistema. O Tropeiro não a vê.
- Durante uma ação, os controles do serviço ficam desligados.
- Se o systemd não deixa mudar a inicialização, a opção fica desligada.

## No código

`domain/service.py`, `infrastructure/systemd.py` e `ui/main_window.py`. Testes em `tests/integration/test_service.py`.
