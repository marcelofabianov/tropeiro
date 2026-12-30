# Instalar modelos

Mostra a biblioteca do Ollama em uma tabela e instala a versão escolhida. [Como usar](../../GUIA.md#instalar-modelos).

## Tabela

| Funcionalidade | Como se comporta |
|---|---|
| Lista | Nome, nota, se já está instalado, downloads, parâmetros e recursos |
| Busca | No nome, na descrição e nos recursos, com ou sem acentos |
| Ordenação | Por modelo, nota ou downloads |
| Favoritos | Estrela em cada modelo e o filtro **Só favoritos**, que fica salvo |
| Atualização | No máximo uma vez por dia, ao abrir a tabela, ou quando a pessoa pede |

## Versões e download

| Funcionalidade | Como se comporta |
|---|---|
| Versões | Tamanho, nota, contexto e tipo de entrada de cada uma |
| Instalar | Vários downloads ao mesmo tempo, com progresso na tabela e na janela principal |
| Cancelar e retomar | Instalar o mesmo modelo de novo continua de onde parou |

## Nota de 0 a 5

Diz se o modelo cabe na GPU e na memória. Não mede velocidade nem qualidade. Na tabela, é uma estimativa pelo número de parâmetros; nas versões, usa o tamanho real. [Critério de cada nota](../../GUIA.md#a-nota-de-0-a-5).

## Regras

- A lista vem das páginas públicas de `ollama.com/library`. O download é feito pelo Ollama local, que precisa estar ligado.
- Sem internet, a tabela mostra a última lista salva. As versões não abrem.
- Se a página mudar de formato, um aviso aparece no lugar de uma tabela vazia.
- Modelos só de nuvem não podem ser instalados. Os da comunidade não aparecem.
- Fechar o Tropeiro durante um download pede confirmação.

## No código

`domain/catalog.py`, `domain/fitness.py`, `infrastructure/library_site.py`, `infrastructure/model_downloads.py`, `infrastructure/catalog_store.py`, `infrastructure/hardware.py`, `ui/library_window.py`, `ui/variants_window.py` e `ui/downloads_group.py`. Decisão na [ADR 002](../adr/002-biblioteca-e-sqlite.md). Testes em `tests/integration/test_library.py`, `tests/unit/test_catalog.py`, `tests/unit/test_fitness.py` e `tests/e2e/test_library_site.py`.
