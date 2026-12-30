# Abrir agente

Abre um agente de código já configurado. [Como usar](../../GUIA.md#abrir-um-agente-de-código).

## O que cada agente aceita

| Escolha | opencode | Claude Code | Codex |
|---|---|---|---|
| Modelos do Ollama | Sim | Sim | Sim |
| Modelos da conta | Não | Sim | Sim |
| Permissões | Padrão, perguntar antes, somente leitura e aprovar tudo | Padrão, planejar, perguntar antes, aceitar edições e automático (só com a conta) | Padrão, somente leitura, gravar na pasta e gravar sem perguntar |
| Conversa | Nova ou a última | Nova, a última ou escolher na lista | Nova, a última ou escolher na lista |
| Pastas adicionais | Não | Sim | Só com as permissões que gravam |
| Cópia separada (worktree) | Não | Sim | Sim |

## Demais funcionalidades

| Funcionalidade | Como se comporta |
|---|---|
| Raciocínio | Mostra só os níveis que o modelo aceita |
| Pastas recentes | As 5 últimas usadas que ainda existem |
| Aviso de destino | Diz se a conversa fica no computador ou para qual empresa vai |
| Aviso de contexto | Avisa quando o modelo local tem menos de 64 mil tokens ou não define o contexto |
| Escolhas salvas | Cada agente volta com as últimas escolhas dele. As mesmas opções podem virar um [perfil](perfis.md) |
| Onde abrir | Terminal, Herdr ou Orca. Veja [Onde abrir](onde-abrir.md) |

## Regras

- **Local fica local:** com um modelo do Ollama, o agente não recorre a modelos da nuvem.
- As configurações dos agentes não são alteradas. Tudo vale só para aquela abertura.
- Combinação que o agente não aceita não pode ser criada.
- No opencode, **Perguntar antes** e **Somente leitura** vencem as regras do projeto. Plugins e servidores MCP do projeto continuam fora desse controle.
- Modos sem nenhuma proteção não são oferecidos.
- A cópia separada só vale para conversa nova, em pasta com Git, e o Tropeiro nunca a apaga.
- Só aparecem os agentes instalados.
- Se a pasta, uma pasta adicional ou o agente não existir mais, ele não abre, e a janela diz o motivo.

## No código

`domain/agent.py`, `domain/launch.py`, `domain/reasoning.py`, `infrastructure/agent_launcher.py`, `infrastructure/codex_catalog.py`, `infrastructure/choice_store.py`, `ui/agent_window.py`, `ui/recent_directories_button.py` e `ui/extra_directories_row.py`. Decisões nas ADRs [003](../adr/003-pastas-adicionais.md), [004](../adr/004-worktree.md) e [005](../adr/005-permissoes-do-opencode.md). Testes em `tests/unit/test_launch.py`, `tests/unit/test_reasoning.py`, `tests/integration/test_agent.py` e, com os agentes reais, `tests/e2e/`.
