# ADR 004: cópia separada do projeto (worktree)

**Situação:** aceita em 29/12/2026.

## Contexto

O agente e a pessoa mexem nos mesmos arquivos. O Git resolve isso com uma worktree. O Claude Code e o Codex têm `--worktree`. Com os programas instalados (Claude Code 2.1.358, Codex 0.180.0), verificamos:

- os dois terminam com erro em uma pasta sem Git;
- o Claude Code parte da branch padrão do remoto, a não ser com `worktree.baseRef` igual a `head`, e termina com erro se a pessoa ainda não confiou na pasta;
- o Codex parte do commit atual, sem branch, e a cópia continua lá quando ele fecha.

## Decisão

1. Quem cria a cópia é o próprio agente. O Tropeiro só passa a opção.
2. O Claude Code recebe `baseRef: head` em `--settings`, só naquela abertura, para os dois partirem do commit atual.
3. A opção só vale para uma conversa nova, em pasta com Git, e não aparece no opencode, que não a tem.
4. Com a cópia ligada, o Tropeiro espera o agente terminar. Se houver erro, o terminal fica aberto com a explicação.

## Alternativas

- **O Tropeiro criar com `git worktree`:** valeria para os três, mas ele teria de cuidar de nomes, branches e limpeza, e poderia apagar trabalho da pessoa.
- **Ler as configurações do Claude Code para saber se a pasta é confiável:** depende de um arquivo interno, que pode mudar.

## Consequências

- O Tropeiro nunca apaga uma cópia. O guia ensina como fazer isso.
- Um teste `e2e` avisa se o ponto de partida mudar em algum dos agentes.
