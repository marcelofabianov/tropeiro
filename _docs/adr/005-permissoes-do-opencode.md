# ADR 005: permissões do opencode acima das do projeto

**Situação:** aceita em 29/12/2026.

## Contexto

No opencode, as regras de um agente vencem as globais, e um projeto pode trazer o próprio `opencode.json`. O Tropeiro mandava só regras globais. Com o opencode 2.6.7, verificamos que, em **Somente leitura** e **Perguntar antes**, um projeto com regras no agente `build`, ou em um subagente, conseguia editar arquivos e executar comandos sem perguntar. O modelo continuava local.

## Decisão

Nesses dois modos, e só naquela abertura:

1. As regras vão também nos agentes `build`, `plan` e `general`. O `explore`, que só pesquisa, fica sempre em somente leitura.
2. O agente inicial é o `build`.
3. Só os subagentes `general` e `explore` podem ser chamados.

**Padrão** e **Aprovar tudo** continuam seguindo o `opencode.json`.

## Alternativas

- **Proibir todos os subagentes:** mais simples, mas tira a pesquisa em paralelo de quem usa esses modos.
- **Migrar para o formato da versão 2 (`permissions`):** não corrige a falha. A documentação diz que o formato anterior continua aceito, e os testes confirmam.

## Consequências

- Subagentes próprios da pessoa não funcionam nesses dois modos.
- Se a pessoa trocar para outro agente dentro do opencode, valem as regras dele.
- Plugins e servidores MCP trazidos pelo projeto continuam fora do alcance: pela documentação, o opencode os carrega ao abrir. O guia avisa.
- O teste `test_opencode_project_rules.py` abre um projeto que tenta escapar pelos dois caminhos.
