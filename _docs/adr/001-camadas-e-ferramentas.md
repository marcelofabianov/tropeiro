# ADR 001: camadas, idioma e ferramentas

**Situação:** aceita em 24/12/2026.

## Contexto

O aplicativo nasceu num arquivo só, que chegou a 892 linhas e misturava janela, systemd, API, GPU e terminal. O nome "Ollama Monitor" também deixou de servir quando ele passou a abrir agentes.

## Decisão

1. O nome passa a ser **Tropeiro**.
2. O código tem três camadas: `domain`, `infrastructure` e `ui`.
3. O código fica em inglês; a tela, a documentação e os commits, em português.
4. Entram `ruff`, `pytest`, `coverage`, `Makefile` e hooks do Git, só no desenvolvimento.

## Alternativas

- **Hexagonal completa**, com portas e casos de uso: pesada para o tamanho do projeto. Há uma implementação de cada parte externa.
- **Só dividir o arquivo:** nada impediria a mistura de voltar.

## Consequências

- As regras dos agentes são testadas sem abrir janela.
- Um teste reprova import entre camadas erradas e função ou arquivo longo.
- As janelas usam as classes da infraestrutura diretamente. Se surgir uma segunda implementação de alguma delas, a decisão deve ser revista.
