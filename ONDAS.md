# Ondas de funcionalidades

Cada onda é entregue e testada antes de a próxima começar.

## Base (pronta)

- [x] Estado do serviço, atualizado a cada 2 segundos
- [x] Iniciar e parar
- [x] Aviso de erro
- [x] Atalho no menu do GNOME

## Onda 1: memória (pronta)

- [x] Modelos carregados: nome, memória ocupada e tempo até descarregar
- [x] Liberar a memória de um modelo sem parar o Ollama
- [x] Confirmar antes de parar quando houver modelo carregado

## Onda 2: controle do serviço (pronta)

- [x] Ligar junto com o computador (ativar e desativar)
- [x] Reiniciar
- [x] Ver as últimas linhas do log

## Onda 3: modelos e GPU (pronta)

- [x] Modelos instalados, com o tamanho em disco e opção de apagar
- [x] Uso da GPU ao vivo (memória e carga)

## Onda 4: atalhos (pronta)

- [x] Abrir o opencode no terminal com modelo, nível de raciocínio e pasta
- [x] Escolher as permissões: padrão, perguntar antes, somente leitura ou aprovar tudo

## Onda 5: abrir agente (pronta)

- [x] Escolher entre opencode, Claude Code e Codex
- [x] Modelos do Ollama ou da conta, com aviso de para onde vai o conteúdo do projeto
- [x] Esforço, permissões e conversa (nova, continuar ou escolher)
- [x] Avisar quando o contexto do modelo local é pequeno

## Organização: Tropeiro (pronta)

- [x] Nome novo e código em camadas
- [x] Regras, pilares, `Makefile`, hooks do Git e cobertura mínima

## Onda 6: instalar modelos (pronta)

- [x] Tabela com a biblioteca do Ollama, busca e ordenação
- [x] Versões de cada modelo, com tamanho, contexto e instalação
- [x] Progresso e cancelamento do download
- [x] Favoritos
- [x] Nota de 0 a 5 de cada modelo para o computador
- [x] Banco SQLite para favoritos, configurações e escolhas dos agentes

## Onda 7: perfis (pronta)

- [x] Salvar combinações com nome e abri-las pela janela principal
- [x] Abrir um perfil pelo botão direito no ícone

## Onda 8: extras (pronta)

- [x] Pastas recentes
- [x] Pastas adicionais
- [x] Worktree do Git

## Onda 9: onde abrir (em andamento)

- [x] Escolher o terminal, o Herdr ou o Orca
- [ ] VS Code, com uma extensão própria

## Fora do escopo

Chat: o terminal já resolve, e a janela deve continuar simples.

Busca na web: com um modelo local, o que o agente pesquisa sairia do computador.

Modos sem nenhuma proteção, como o `bypassPermissions` do Claude Code: quem precisar usa no terminal.
