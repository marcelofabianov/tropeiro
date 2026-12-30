# Modelos instalados

Lista o que está no disco e apaga o que não é mais usado. [Como usar](../../GUIA.md#apagar-modelos-que-você-não-usa).

| Funcionalidade | Como se comporta |
|---|---|
| Lista | Do maior para o menor, com o tamanho e o número de parâmetros |
| Apagar | Remove o modelo do disco, depois de confirmar |

## Regras

- Precisa do Ollama em execução.
- Modelo na memória não é apagado: a janela pede para liberá-lo antes.
- Apagar não tem volta, e a confirmação diz isso. O espaço liberado pode ser menor que o mostrado, porque modelos compartilham arquivos.

## No código

`infrastructure/ollama_api.py` e `ui/models_window.py`. Testes em `tests/integration/test_models.py`.
