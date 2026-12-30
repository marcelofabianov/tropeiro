# Guia do Tropeiro

Como usar cada parte do aplicativo. As imagens usam modelos de exemplo.

- [Abrir o Tropeiro](#abrir-o-tropeiro)
- [Ligar e desligar o Ollama](#ligar-e-desligar-o-ollama)
- [Ver o uso da GPU](#ver-o-uso-da-gpu)
- [Liberar a memória](#liberar-a-memória)
- [Instalar modelos](#instalar-modelos)
- [Apagar modelos que você não usa](#apagar-modelos-que-você-não-usa)
- [Abrir um agente de código](#abrir-um-agente-de-código)
- [Salvar perfis](#salvar-perfis)
- [Ver os logs](#ver-os-logs)
- [Onde ficam os seus dados](#onde-ficam-os-seus-dados)
- [Problemas comuns](#problemas-comuns)

## Abrir o Tropeiro

Na primeira vez, abra um terminal na pasta do projeto e rode `make install`. Depois disso, o **Tropeiro** aparece no menu do GNOME. Se você mudar a pasta de lugar, rode o comando de novo.

As janelas que se abrem a partir da principal fecham com **Esc**.

## Ligar e desligar o Ollama

O título da janela mostra o estado do serviço, atualizado a cada 2 segundos. Se ele estiver parado, clique em **Iniciar**.

<img src="_docs/imagens/parado.png" width="300" alt="Janela com o serviço parado e o botão Iniciar">

Com o Ollama ligado, a janela mostra também o uso da GPU e os modelos na memória.

<img src="_docs/imagens/principal.png" width="300" alt="Janela com o serviço em execução">

- **Parar:** desliga o Ollama e libera toda a memória que ele usa.
- **Reiniciar:** desliga e liga de novo. Ajuda quando ele trava.
- **Ligar junto com o computador:** ativa ou desativa a inicialização automática. Não liga nem desliga o Ollama na hora.

O sistema pode pedir a sua senha em cada uma dessas ações. O Tropeiro não a vê nem a guarda.

O aplicativo confirma antes de parar ou reiniciar se houver um modelo na memória ou sendo instalado, porque a resposta ou o download seria interrompido.

<img src="_docs/imagens/confirmar-parada.png" width="300" alt="Confirmação antes de parar o Ollama">

## Ver o uso da GPU

O bloco **GPU** mostra a **carga**, que é o quanto a placa está trabalhando, e a **memória** ocupada por todos os programas, não só pelo Ollama. Só funciona com placas AMD que usam o driver `amdgpu`.

## Liberar a memória

Em **Modelos na memória**, cada linha mostra quanto o modelo ocupa e em quanto tempo ele sai sozinho.

Clique em **Liberar** para tirá-lo da memória agora. O Ollama continua ligado, o modelo continua instalado e não é preciso senha. Se ele estiver respondendo, sai quando terminar.

## Instalar modelos

1. Clique em **Instalar modelos**. A tabela mostra a biblioteca do Ollama, do mais baixado para o menos baixado.

   <img src="_docs/imagens/instalar-modelos.png" width="640" alt="Tabela de modelos com favoritos, busca e um download em andamento">

2. Clique no modelo para ver as versões, com tamanho, nota e contexto, e escolha uma em **Instalar**.

   <img src="_docs/imagens/versoes.png" width="480" alt="Versões de um modelo, com tamanho, nota, contexto e o botão Instalar">

3. Acompanhe o progresso na tabela ou na janela principal. Dá para instalar mais de um modelo ao mesmo tempo.

   <img src="_docs/imagens/instalando.png" width="300" alt="Janela principal com um modelo sendo instalado">

O download continua se você fechar a tabela, mas para se você fechar o Tropeiro, que avisa antes. O **X** ao lado do progresso cancela. Para continuar de onde parou, instale o mesmo modelo de novo.

O Ollama precisa estar ligado para instalar. Para ver a lista, não.

### Qual versão escolher

- **Tamanho:** prefira notas 4 e 5. Entre elas, versões maiores costumam responder melhor.
- **`latest`:** é a versão que o Ollama escolhe quando você não indica outra. Costuma ser igual a uma das outras da lista.
- **Para agentes de código:** procure modelos com o recurso **ferramentas** e contexto de 64K ou mais. O contexto da tabela é o máximo do modelo; o Ollama pode usar menos.

### Encontrar um modelo

- **Busca:** procura no nome, na descrição e nos recursos, com ou sem acentos: `raciocinio` encontra os modelos com raciocínio. A descrição, em inglês, aparece ao passar o mouse no nome.
- **Ordenar:** clique em **Modelo**, **Nota** ou **Downloads** no topo da tabela.
- **Favoritos:** clique na estrela. **Só favoritos** filtra a lista, e a escolha fica salva.
- **Lista:** é atualizada uma vez por dia. A seta circular atualiza na hora. Sem internet, aparece a última lista salva, mas as versões não abrem.

| Coluna | O que mostra |
|---|---|
| **Nota** | Se o modelo cabe no seu computador, de 0 a 5 |
| **Instalado** | "Sim" quando você já tem alguma versão dele |
| **Downloads** | Quantas vezes foi baixado no mundo todo |
| **Parâmetros** | Os tamanhos disponíveis: `8b` são 8 bilhões de parâmetros. Mais parâmetros ocupam mais memória |
| **Recursos** | O que ele sabe fazer além de texto: usar ferramentas, raciocinar, ver imagens |

### A nota de 0 a 5

Diz se o modelo cabe na memória do seu computador. Quanto mais ele cabe na placa de vídeo, mais rápido responde.

| Nota | O que significa | Critério |
|---|---|---|
| **5** | Folgado: sobra espaço para conversas longas | Usa até 60% da memória disponível da GPU |
| **4** | Cabe inteiro na GPU | Usa até 100% dela |
| **3** | A maior parte fica na GPU e o resto na memória comum | Ao menos 60% do modelo cabe na GPU |
| **2** | Lento: a maior parte fica na memória comum | Menos de 60% cabe na GPU |
| **1** | No limite: pode travar outros programas | Usa mais de 85% da GPU e da memória somadas |
| **0** | Não roda | Não cabe nem somando as duas |

- **Na tabela**, a nota é a do melhor tamanho do modelo: "5 · até 8b" quer dizer que as versões de até 8b têm nota 5. É uma estimativa pelo número de parâmetros.
- **Nas versões**, cada uma tem a própria nota, calculada pelo tamanho real.
- **"—"** aparece quando o site não informa os parâmetros. Clique no modelo para ver a nota das versões.

A conta soma 20% ao tamanho do arquivo, para a conversa, e reserva 10% da GPU e 20% da memória para o sistema. Um contexto muito grande pode precisar de mais. A nota não mede a qualidade das respostas nem a velocidade exata. Sem uma GPU compatível, a nota máxima é 2.

### O que não dá para instalar por aqui

**Modelos só de nuvem** aparecem na tabela com o recurso **nuvem**, mas não têm versão para o seu computador. Ao abrir um deles, a janela avisa.

**Modelos da comunidade** não aparecem, porque a tabela só tem a biblioteca oficial. Os da comunidade, com nome no formato `autor/modelo`, continuam sendo instalados pelo terminal. Eles aparecem normalmente em **Modelos instalados**.

## Apagar modelos que você não usa

1. Clique em **Modelos instalados**. A lista vai do maior para o menor.

   <img src="_docs/imagens/modelos-instalados.png" width="380" alt="Lista de modelos instalados, cada um com uma lixeira">

2. Clique na lixeira do modelo e confirme em **Apagar**.

   <img src="_docs/imagens/apagar-modelo.png" width="380" alt="Confirmação antes de apagar um modelo">

**Apagar não tem volta:** para usar o modelo de novo, será preciso baixá-lo ou criá-lo outra vez.

- Só dá para apagar modelos parados. Se ele estiver na memória, clique antes em **Liberar** na janela principal.
- O espaço liberado pode ser menor do que o tamanho mostrado, porque modelos derivados um do outro compartilham arquivos.

## Abrir um agente de código

O aplicativo abre o opencode, o Claude Code ou o Codex, já configurado. Só aparecem os que estão instalados. Em **Abrir em**, você escolhe [onde ele abre](#onde-abrir).

1. Clique em **Abrir agente**.
2. Escolha o agente, as opções e a pasta do projeto. O texto acima do botão diz se a conversa fica no seu computador ou vai para a nuvem.
3. Clique em **Abrir**.

<img src="_docs/imagens/agente-local.png" width="420" alt="Abrir o opencode com um modelo do Ollama">

### Modelos: do Ollama ou da conta

- **Do Ollama:** a conversa fica no seu computador. O Ollama precisa estar ligado. O programa ainda pode acessar a internet por conta própria, por exemplo para se atualizar.
- **Da conta:** usa a sua conta da Anthropic (Claude Code) ou da OpenAI (Codex), e **o conteúdo do projeto é enviado a ela**. Funciona mesmo com o Ollama parado.

O opencode abre só com modelos do Ollama. Para usar outros provedores, abra-o direto no terminal.

<img src="_docs/imagens/agente-conta.png" width="420" alt="Abrir o Claude Code com um modelo da conta">

**Contexto pequeno:** agentes precisam de espaço para ler o projeto. Se o modelo local tiver menos de 64 mil tokens de contexto, a janela avisa. Ele abre mesmo assim, mas pode esquecer partes da conversa.

### Raciocínio

Mostra só o que o modelo aceita. Alguns apenas ligam e desligam; outros têm níveis. Mais raciocínio costuma dar respostas melhores e mais lentas.

### Permissões

| Agente | Opção | O que o modelo pode fazer |
|---|---|---|
| Todos | Padrão | Segue a configuração do próprio programa. No opencode sem regras, edita e executa comandos **sem perguntar** |
| opencode | Perguntar antes | Pede aprovação para editar arquivos e executar comandos |
| opencode | Somente leitura | Lê e pesquisa, mas não edita nem executa comandos |
| opencode | Aprovar tudo | Nunca pergunta. Só respeita o que estiver negado |
| Claude Code | Planejar | Propõe um plano antes de alterar qualquer coisa |
| Claude Code | Perguntar antes | Pede aprovação para editar arquivos e executar comandos |
| Claude Code | Aceitar edições | Edita sem perguntar e pede aprovação para comandos |
| Claude Code | Automático | Um classificador decide o que segue sem perguntar. Só com modelos da conta |
| Codex | Somente leitura | Lê o projeto. Para alterar algo, precisa pedir |
| Codex | Gravar na pasta | Edita só dentro das pastas escolhidas e pede para sair delas |
| Codex | Gravar sem perguntar | Edita só dentro das pastas escolhidas e nunca pergunta |

Na dúvida, use **Perguntar antes** ou, no Codex, **Gravar na pasta**.

No opencode, **Perguntar antes** e **Somente leitura** vencem as regras do `opencode.json`, seu ou do projeto. Nesses dois modos, ele começa pelo agente `build` e só chama os subagentes `general` e `explore`. Se você trocar, dentro do opencode, para um agente criado por você ou pelo projeto, valem as regras dele.

**Projeto de alguém em quem você não confia:** nenhuma permissão protege por completo. O opencode carrega sozinho, ao abrir, os plugins (`.opencode/plugins/`) e os servidores MCP que o projeto traz, e eles podem executar comandos. Olhe a pasta `.opencode` e o `opencode.json` antes de abrir.

### Conversa

Comece uma conversa nova ou continue a última. No Claude Code e no Codex, também dá para escolher em uma lista, que aparece no terminal.

No opencode, uma conversa continuada mantém o modelo que ela já usava, mesmo que você escolha outro.

### Pasta

Clique na linha **Pasta** para procurar a do projeto. O botão do relógio, na mesma linha, mostra as 5 últimas pastas em que você abriu um agente, por qualquer caminho: a janela, um perfil ou o menu do ícone. As que foram apagadas não aparecem, e o botão só existe depois da primeira abertura.

### Pastas adicionais

O Claude Code e o Codex podem usar outras pastas além da do projeto, como a de uma biblioteca sua. Clique em **+** na linha **Pastas adicionais** para escolher cada uma.

- **O que o agente pode fazer:** o mesmo que na pasta do projeto, conforme as permissões.
- **Nuvem:** com um modelo da conta, o conteúdo delas também é enviado à empresa.
- **Codex:** só funciona com **Gravar na pasta** ou **Gravar sem perguntar**, porque ele não abre com pastas em que não pode gravar.
- **opencode:** não tem essa opção. Ele já acessa outras pastas sem perguntar, a não ser que o seu `opencode.json` diga o contrário. Informe o caminho na conversa.

### Cópia separada (worktree)

Com a opção ligada, o Claude Code ou o Codex trabalha em uma cópia do projeto, criada pelo Git, e não mexe nos arquivos que você está editando. Só vale para uma conversa nova em uma pasta com Git.

A cópia parte do último commit da sua branch. **O que você ainda não salvou em um commit não vai para ela.**

| | Claude Code | Codex |
|---|---|---|
| Onde fica | `.claude/worktrees/`, dentro do projeto | `~/.codex/worktrees/` |
| Branch | Nova, com o nome `worktree-` e mais algumas palavras | Nenhuma: crie uma antes de fazer commits |
| Ao sair | Se houver mudanças, pergunta se mantém a cópia. Se você mandar remover, o trabalho dela é apagado | A cópia continua lá |

- **Primeira vez com o Claude Code em um projeto:** abra-o uma vez sem a cópia e aceite confiar na pasta. Sem isso, ele termina com erro, e o terminal fica aberto para você ler o motivo.
- **`.claude/` aparece como arquivo novo no Git:** adicione `.claude/worktrees/` ao `.gitignore`.
- **Apagar uma cópia:** no terminal, na pasta do projeto, `git worktree list` mostra todas, e `git worktree remove caminho` apaga uma. O Tropeiro nunca apaga.

O opencode não tem essa opção.

### Onde abrir

Em **Abrir em**, escolha o programa que recebe o agente. A lista só mostra os que estão instalados.

| Opção | O que acontece |
|---|---|
| **Automático** | Usa o primeiro terminal encontrado, nesta ordem: Tilix, Ghostty e Ptyxis |
| **Tilix, Ghostty ou Ptyxis** | Abre em uma janela do terminal escolhido |
| **Herdr** | Abre em uma aba nova, no workspace da pasta. Se o Herdr estiver fechado, o Tropeiro o abre antes em um terminal |
| **Orca** | Abre em um terminal do projeto. Se o Orca estiver fechado, ele é aberto antes, o que leva alguns segundos |

- **Pasta nova no Orca:** ela entra na lista de projetos dele. Para tirá-la de lá, use o próprio Orca.
- **O lugar não muda as proteções:** o modelo local e as permissões valem do mesmo jeito em todos.
- **Se o programa escolhido não abrir,** o Tropeiro avisa e não abre em outro.

### Repetir a última abertura

As escolhas de cada agente ficam salvas. Para repetir a última sem abrir a janela, clique com o botão direito no ícone do aplicativo e escolha **Abrir o último agente**. Se algo impedir, como uma pasta apagada, a janela principal se abre e mostra o motivo.

## Salvar perfis

Um perfil guarda com um nome todas as escolhas de **Abrir agente**: agente, modelo, raciocínio, permissões, conversa, pastas e onde abrir.

1. Em **Abrir agente**, faça as escolhas e clique em **Salvar como perfil**.
2. Confira o nome, que já vem com o da pasta, e clique em **Salvar**.

   <img src="_docs/imagens/salvar-perfil.png" width="420" alt="Janela que pede o nome do perfil">

Os perfis aparecem na janela principal, com o agente e o modelo. O ícone de nuvem marca os que enviam o conteúdo do projeto para uma empresa. Passe o mouse no perfil para ver a pasta e onde ele abre.

<img src="_docs/imagens/perfis.png" width="300" alt="Janela principal com dois perfis">

- **Abrir:** clique no perfil. Outra forma é clicar com o botão direito no ícone do aplicativo e escolher o nome. No menu, os que usam a nuvem têm "(nuvem)" ao lado.
- **Editar:** clique no lápis, mude o que quiser, inclusive o nome, e clique em **Salvar alterações**. Fechar a janela sem salvar não muda nada.
- **Apagar:** clique na lixeira e confirme. O projeto e as conversas não são apagados.

<img src="_docs/imagens/editar-perfil.png" width="420" alt="Janela para editar um perfil, com o nome e as escolhas">

Se algo do perfil não existir mais, como a pasta ou o modelo, um aviso aparece no topo dessa janela. Com o Ollama parado, um perfil local pode ser editado, mas sem trocar de modelo.

Perfis com modelo local precisam do Ollama ligado. A janela principal avisa se ele estiver parado, mas o menu do ícone não. Se um perfil do menu não puder abrir, como quando a pasta foi apagada, a janela principal aparece com o motivo.

Abrir um perfil também o torna a última abertura, usada por **Abrir o último agente**.

## Ver os logs

Clique em **Ver logs** para ler até 200 linhas recentes. A seta circular atualiza a lista.

<img src="_docs/imagens/logs.png" width="640" alt="Janela com os logs do Ollama">

As consultas que o próprio aplicativo faz ao Ollama (`/api/ps`) não aparecem nessa janela.

## Onde ficam os seus dados

Perfis, favoritos, filtro da tabela, pastas recentes e as últimas escolhas de cada agente ficam só no seu computador, em `~/.local/share/tropeiro/tropeiro.db`. Para começar do zero, feche o Tropeiro e apague esse arquivo. Os modelos instalados não são afetados.

O Tropeiro acessa a internet só para ler a lista de modelos em `ollama.com`. Quem baixa os modelos é o Ollama.

## Problemas comuns

| O que acontece | O que fazer |
|---|---|
| O estado é **Falhou** | Abra **Ver logs** para ver o motivo e clique em **Iniciar** |
| **Modelos instalados** está apagado | O Ollama está parado: clique em **Iniciar** |
| "Aguardando a resposta do Ollama…" não some | Clique em **Reiniciar** |
| O botão **Instalar** está apagado | O Ollama está parado, ou essa versão já está instalada |
| "A página da biblioteca mudou de formato" | O site do Ollama mudou, e o aplicativo precisa ser atualizado. Instale pelo terminal: `ollama pull nome` |
| O download falhou | A mensagem na janela principal diz o motivo. Instale de novo para continuar de onde parou |
| Um modelo com nota 5 está lento | Veja em **Modelos na memória** quanto dele está na GPU. Outros programas ou modelos podem estar ocupando a placa |
| O bloco **GPU** não aparece | Só funciona com placas AMD que usam o driver `amdgpu` |
| Um agente não aparece na lista | Confira se ele está instalado: rode o nome dele (`opencode`, `claude` ou `codex`) no terminal |
| Os perfis não aparecem no botão direito | Rode `make install` na pasta do projeto |
| "Nenhum terminal encontrado" | Instale o Tilix, o Ghostty ou o Ptyxis, ou escolha o Orca em **Abrir em** |
| "Herdr não foi encontrado", ou outro programa | Ele foi escolhido antes e não está mais instalado. Escolha outro em **Abrir em** ou, se for um perfil, edite-o pelo lápis |
| "Orca não respondeu", ou outro programa | Abra o programa uma vez por fora do Tropeiro e tente de novo |
| "A pasta não existe mais" | Escolha outra pasta em **Abrir agente** ou, se for um perfil, edite-o pelo lápis |
| "A cópia separada precisa de uma pasta com Git" | Escolha uma pasta com Git ou desligue a **Cópia separada** |
| "Uma das pastas adicionais não existe mais" | Edite o perfil pelo lápis e salve: as que sumiram já saem da lista |
