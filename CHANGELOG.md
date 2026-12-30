# Changelog

As mudanças do Tropeiro, da mais nova para a mais antiga. As versões seguem o [versionamento semântico](https://semver.org/lang/pt-BR/):

- **maior** (2.0.0): perde algo que já funcionava, como uma opção de linha de comando ou os dados salvos;
- **menor** (1.1.0): funcionalidade nova;
- **correção** (1.0.1): conserto ou ajuste, sem nada novo.

Antes da 1.0.0, o que seria uma versão maior sobe a menor. Cada mudança entra primeiro em **Não lançado**. Ao criar a tag, essa seção vira a versão nova, com a data.

## [Não lançado]

## [1.1.0] - 2026-12-30

### Novo

- **Abrir em:** em **Abrir agente**, escolha onde o agente abre: Tilix, Ghostty, Ptyxis, Herdr ou Orca. A lista mostra os que estão instalados, e a escolha fica salva em cada agente e nos perfis. **Automático** continua usando o primeiro terminal encontrado.
- **Editar perfil:** o lápis ao lado de cada perfil abre as escolhas dele para mudar qualquer uma, inclusive o nome. Se algo do perfil não existir mais, como a pasta ou o modelo, a janela avisa.

### Melhorado

- **Perfis na janela principal:** cada um mostra só o nome, o agente e o modelo. Uma nuvem marca os que enviam o projeto para uma empresa, e os detalhes aparecem ao passar o mouse.
- **Falha ao abrir pelo menu do GNOME:** a janela do Tropeiro aparece com o motivo. Antes, aparecia sem explicação.

## [1.0.0] - 2026-12-29

### Novo

- **Pastas recentes:** em **Abrir agente**, um botão na linha **Pasta** mostra as 5 últimas pastas usadas, para escolher sem procurar.
- **Pastas adicionais:** o Claude Code e o Codex podem usar outras pastas além da do projeto. Elas ficam salvas nas escolhas e nos perfis. No Codex, só com as permissões que gravam na pasta.
- **Cópia separada (worktree):** em um projeto com Git, o Claude Code e o Codex podem trabalhar em uma cópia, sem mexer no que você está editando. Ela parte do último commit.

### Corrigido

- **Permissões do opencode:** **Somente leitura** e **Perguntar antes** agora valem mesmo quando o `opencode.json`, seu ou do projeto, tem regras próprias para um agente. Antes, essas regras venciam, e o opencode podia editar arquivos e executar comandos sem perguntar.

## [0.2.1] - 2026-12-29

### Corrigido

- **Abrir dois agentes em seguida:** cada terminal abre a escolha com que foi criado. Antes, os dois podiam abrir a segunda, e um perfil local acabava na nuvem.

## [0.2.0] - 2026-12-24

### Novo

- **Perfis:** salva com um nome as escolhas de **Abrir agente** e as abre com um clique, na janela principal ou pelo botão direito no ícone.

## [0.1.0] - 2026-12-24

Primeira versão.

### Novo

- **Controle do serviço:** inicia, para e reinicia o Ollama, e define se ele liga junto com o computador. Pede confirmação antes de interromper uma resposta.
- **Modelos na memória:** mostra quanto cada um ocupa e quando sai, e libera a memória sem parar o Ollama.
- **Modelos instalados:** lista os modelos do disco e apaga os que não estão em uso.
- **Instalar modelos:** tabela com a biblioteca do Ollama, com busca, ordenação e favoritos. Instala a versão escolhida, com progresso e cancelamento.
- **Nota de 0 a 5:** diz se cada modelo e cada versão da tabela cabe na GPU e na memória do computador.
- **Uso da GPU:** carga e memória da placa AMD, atualizadas a cada 2 segundos.
- **Logs:** as últimas linhas do log do serviço.
- **Abrir agente:** abre o opencode, o Claude Code ou o Codex no terminal, com modelo, raciocínio, permissões, conversa e pasta. Avisa quando o conteúdo do projeto vai para a nuvem e quando o contexto do modelo é pequeno.
- **Abrir o último agente:** repete a última abertura pelo botão direito no ícone.
- **Dados salvos:** favoritos, configurações e escolhas de cada agente ficam em um banco SQLite, em `~/.local/share/tropeiro/tropeiro.db`.
- **Atalho no menu do GNOME:** criado por `make install`.

[Não lançado]: https://github.com/marcelofabianov/tropeiro/compare/v1.1.0...develop
[1.1.0]: https://github.com/marcelofabianov/tropeiro/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/marcelofabianov/tropeiro/compare/v0.2.1...v1.0.0
[0.2.1]: https://github.com/marcelofabianov/tropeiro/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/marcelofabianov/tropeiro/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/marcelofabianov/tropeiro/releases/tag/v0.1.0
