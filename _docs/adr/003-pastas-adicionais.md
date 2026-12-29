# ADR 003: pastas adicionais

**Situação:** aceita em 29/12/2026.

## Contexto

O agente às vezes precisa de outra pasta além da do projeto. O Claude Code e o Codex têm `--add-dir`. Com os programas instalados (Claude Code 2.1.358, Codex 0.180.0), verificamos:

- o Claude Code aceita as pastas em todas as permissões que oferecemos;
- o Codex fecha com erro se não puder gravar nelas. Isso acontece em **Somente leitura** e pode acontecer no **Padrão**, que depende da configuração da pessoa;
- o opencode não tem a opção. Pela documentação da versão 2, ele já acessa outras pastas sem perguntar.

## Decisão

1. As pastas fazem parte de `LaunchChoice`, que recusa as combinações que o agente não aceita.
2. No Codex, só valem com **Gravar na pasta** e **Gravar sem perguntar**.
3. O opencode não mostra a opção.
4. Se uma das pastas não existir mais, o agente não abre e a janela avisa.

## Alternativas

- **Regras de `external_directory` no opencode:** mudariam o que a pessoa configurou, sem dar acesso a nada novo.
- **Ignorar a pasta que sumiu:** o agente trabalharia sem algo que a pessoa espera que ele veja.

## Consequências

- O aviso da nuvem passa a citar as pastas adicionais.
- As pastas são guardadas em JSON, em uma coluna de `agent_choice` e de `profile`.
