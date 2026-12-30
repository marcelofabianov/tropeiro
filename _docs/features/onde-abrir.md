# Onde abrir

Escolhe o programa que recebe o agente. [Como usar](../../GUIA.md#onde-abrir).

| Opção | Como abre |
|---|---|
| Automático | No primeiro terminal encontrado: Tilix, Ghostty ou Ptyxis |
| Tilix, Ghostty e Ptyxis | Em uma janela do terminal |
| Herdr | Em uma aba nova do workspace da pasta, que é criado se faltar. Sem janela aberta, o Herdr abre antes em um terminal |
| Orca | Em um terminal do projeto. O Orca é iniciado se estiver fechado, e a pasta que falta é cadastrada |

## Quando falta um programa

| Situação | O que acontece |
|---|---|
| Nunca foi instalado | Não aparece na lista |
| Foi escolhido antes e removido | Aparece como "não encontrado", e abrir mostra um aviso. Em um perfil, dá para trocar pela [edição](perfis.md) |
| Não há nenhum terminal | O automático avisa. O Orca funciona. O Herdr só funciona se já tiver uma janela |
| O programa não responde | A janela avisa |

## Regras

- O agente nunca abre em um lugar diferente do escolhido.
- O comando é o mesmo em todos os lugares, e com ele as proteções do modelo local e das permissões.
- A escolha fica salva em cada agente e em cada perfil.
- No Orca, o terminal é sempre deste computador.

O VS Code ainda não é uma opção: precisa de uma extensão própria, prevista em [ONDAS.md](../../ONDAS.md).

## No código

`domain/place.py`, `infrastructure/terminals.py`, `infrastructure/herdr.py`, `infrastructure/orca.py` e `infrastructure/place_command.py`. Decisão na [ADR 006](../adr/006-onde-abrir.md). Testes em `tests/integration/test_places.py`, com programas falsos.
