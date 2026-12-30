# Memória

Mostra os modelos que o Ollama mantém carregados. [Como usar](../../GUIA.md#liberar-a-memória).

| Funcionalidade | Como se comporta |
|---|---|
| Modelos na memória | Quanto cada um ocupa, quanto está na GPU e em quanto tempo sai sozinho |
| Liberar | Tira o modelo da memória. O Ollama continua ligado e o modelo, instalado |

## Regras

- O bloco só aparece com o Ollama em execução.
- Se o modelo estiver respondendo, ele sai quando terminar.

## No código

`domain/model.py`, `infrastructure/ollama_api.py` e `ui/loaded_models_group.py`. Testes em `tests/integration/test_models.py`.
