# Pilares de desenvolvimento

São os mesmos 12 pilares dos outros projetos, na mesma ordem, com o que cada um significa no Tropeiro. Em caso de conflito, vence o de cima.

| # | Pilar | No Tropeiro |
|---|---|---|
| 1 | **Segurança** | O que a pessoa escolheu como local não sai do computador. O que vai para a nuvem é avisado antes. A senha é pedida pelo sistema |
| 2 | **Defesa** | Resposta inválida do Ollama, do Codex, do kernel ou do arquivo salvo não derruba a janela. Ação que perde algo pede confirmação |
| 3 | **Fronteira de módulo** | `domain` não conhece GTK, rede nem systemd. `infrastructure` não conhece a tela |
| 4 | **Contrato externo** | Dependemos das opções do opencode, do Claude Code e do Codex e da API do Ollama. Os testes `e2e` avisam quando elas mudam |
| 5 | **Comportamento testado** | O teste descreve o que a pessoa vê ou o que o agente recebe, não como o código faz |
| 6 | **Design sólido** | Cada janela recebe de fora o que usa (`Backend`), e por isso o teste troca as partes sem alterar o código |
| 7 | **Clareza** | Nome que revela a intenção, função curta, retorno antecipado |
| 8 | **Simplicidade** | A solução mais simples que atende hoje. Biblioteca padrão antes de dependência |
| 9 | **Sem repetição** | Cada texto, formato e regra de agente existe num lugar só |
| 10 | **Sem excesso** | Nada "para o futuro". O que está fora do escopo fica em `ONDAS.md` |
| 11 | **Domínio** | Valores do domínio são imutáveis e válidos desde a criação |
| 12 | **Regra do Escoteiro** | Deixe o arquivo um pouco melhor do que encontrou, sem misturar isso com outra mudança |

## Exemplos de conflito

| Situação | Decisão |
|---|---|
| Aceitar o modelo da nuvem quando o local falha seria mais cômodo | Não: Segurança vence Simplicidade |
| Criar interfaces para cada parte da infraestrutura | Não: há uma implementação só. Sem excesso |
| Copiar a lista de permissões para a tela | Não: a lista fica no domínio e a tela só dá nome a ela |
