# ADR 002: biblioteca de modelos e SQLite

**Situação:** aceita em 24/12/2026.

## Contexto

O desenvolvedor pediu uma tabela para escolher e instalar modelos, com favoritos, e um banco SQLite para configurações e escolhas. O Ollama não tem uma API que liste os modelos disponíveis: `/api/tags` mostra só os instalados e, no site, só os da nuvem.

## Decisão

1. A lista e as versões são lidas das páginas públicas `ollama.com/library`, que o `robots.txt` permite. A leitura ignora as classes de CSS e usa só links e textos.
2. A lista fica guardada e é renovada no máximo uma vez por dia, ou quando a pessoa pede.
3. O download é feito pelo Ollama local (`/api/pull`), que retoma o que foi interrompido.
4. O SQLite da biblioteca padrão guarda favoritos, configurações, escolhas dos agentes e a cópia da lista. Ele substitui o arquivo JSON, que nunca chegou a ser usado.

## Alternativas

- **Lista fixa no código:** ficaria velha em semanas.
- **Catálogo de terceiros:** mais um serviço para confiar.

## Consequências

- Se o site mudar, a tabela avisa que o formato mudou, em vez de aparecer vazia. O teste `test_library_site.py` percebe a mudança.
- Modelos da comunidade não aparecem, porque não estão nessas páginas.
- O formato do banco só muda com uma migração nova em `database.py`.
