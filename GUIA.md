# Guia do Tropeiro

Como usar cada parte do aplicativo. As imagens usam modelos de exemplo.

- [Ligar e desligar o Ollama](#ligar-e-desligar-o-ollama)
- [Liberar a memória](#liberar-a-memória)
- [Instalar modelos](#instalar-modelos)
- [Apagar modelos que você não usa](#apagar-modelos-que-você-não-usa)
- [Abrir um agente de código](#abrir-um-agente-de-código)
- [Ver os logs](#ver-os-logs)
- [Problemas comuns](#problemas-comuns)

## Ligar e desligar o Ollama

Abra o **Tropeiro** pelo menu do GNOME. O título mostra o estado do serviço. Se ele estiver parado, clique em **Iniciar** e digite a sua senha.

<img src="_docs/imagens/parado.png" width="300" alt="Janela com o serviço parado e o botão Iniciar">

Com o Ollama ligado, a janela mostra também o uso da GPU e os modelos na memória.

<img src="_docs/imagens/principal.png" width="300" alt="Janela com o serviço em execução">

- **Parar:** desliga o Ollama e libera toda a memória que ele usa.
- **Reiniciar:** desliga e liga de novo. Ajuda quando ele trava.
- **Ligar junto com o computador:** ativa ou desativa a inicialização automática. Não liga nem desliga o Ollama na hora.

Se houver um modelo na memória, o aplicativo confirma antes de parar ou reiniciar, porque uma resposta em andamento seria cortada.

<img src="_docs/imagens/confirmar-parada.png" width="300" alt="Confirmação antes de parar o Ollama">

## Liberar a memória

Em **Modelos na memória**, cada linha mostra quanto o modelo ocupa e em quanto tempo ele sai sozinho.

Clique em **Liberar** para tirá-lo da memória agora. O Ollama continua ligado, o modelo continua instalado e não é preciso senha. Se ele estiver respondendo, sai quando terminar.

## Instalar modelos

1. Clique em **Instalar modelos**. A tabela mostra a biblioteca do Ollama, do mais baixado para o menos baixado.

   <img src="_docs/imagens/instalar-modelos.png" width="640" alt="Tabela de modelos com favoritos, busca e um download em andamento">

2. Clique no modelo para ver as versões e escolha uma em **Instalar**.

   <img src="_docs/imagens/versoes.png" width="480" alt="Versões de um modelo, com tamanho, contexto e o botão Instalar">

O download continua se você fechar essas janelas, e o progresso aparece também na janela principal. O **X** cancela. Para continuar de onde parou, instale o mesmo modelo de novo.

- **Busca:** procura no nome, na descrição e nos recursos. A descrição, em inglês, aparece ao passar o mouse no nome.
- **Ordenar:** clique em **Modelo** ou **Downloads** no topo da tabela.
- **Favoritos:** clique na estrela. **Só favoritos** filtra a lista, e a escolha fica salva.
- **Lista:** é atualizada uma vez por dia. A seta circular atualiza na hora. Sem internet, aparece a última lista salva.

A tabela só tem os modelos da biblioteca oficial. Os da comunidade, com nome no formato `autor/modelo`, continuam sendo instalados pelo terminal. Eles aparecem normalmente em **Modelos instalados**.

## Apagar modelos que você não usa

1. Clique em **Modelos instalados**. A lista vai do maior para o menor.

   <img src="_docs/imagens/modelos-instalados.png" width="380" alt="Lista de modelos instalados, cada um com uma lixeira">

2. Clique na lixeira do modelo e confirme em **Apagar**.

   <img src="_docs/imagens/apagar-modelo.png" width="380" alt="Confirmação antes de apagar um modelo">

**Apagar não tem volta:** para usar o modelo de novo, será preciso baixá-lo ou criá-lo outra vez.

- Só dá para apagar modelos parados. Se ele estiver na memória, clique antes em **Liberar** na janela principal.
- O espaço liberado pode ser menor do que o tamanho mostrado, porque modelos derivados um do outro compartilham arquivos.

## Abrir um agente de código

O aplicativo abre o opencode, o Claude Code ou o Codex no terminal, já configurado. Só aparecem os que estão instalados.

1. Clique em **Abrir agente**.
2. Escolha o agente e as opções. O texto acima do botão diz se a conversa fica no seu computador ou vai para a nuvem.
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
| Codex | Gravar na pasta | Edita só dentro da pasta e pede para sair dela |
| Codex | Gravar sem perguntar | Edita só dentro da pasta e nunca pergunta |

Na dúvida, use **Perguntar antes** ou, no Codex, **Gravar na pasta**.

### Conversa

Comece uma conversa nova ou continue a última. No Claude Code e no Codex, também dá para escolher em uma lista.

### Repetir a última abertura

As escolhas de cada agente ficam salvas. Para repetir a última sem abrir a janela, clique com o botão direito no ícone do aplicativo e escolha **Abrir o último agente**.

## Ver os logs

Clique em **Ver logs** para ler até 200 linhas recentes. A seta circular atualiza a lista.

<img src="_docs/imagens/logs.png" width="640" alt="Janela com os logs do Ollama">

As consultas que o próprio aplicativo faz ao Ollama (`/api/ps`) não aparecem nessa janela.

## Problemas comuns

| O que acontece | O que fazer |
|---|---|
| O estado é **Falhou** | Abra **Ver logs** para ver o motivo e clique em **Iniciar** |
| **Modelos instalados** está apagado | O Ollama está parado: clique em **Iniciar** |
| "Aguardando a resposta do Ollama…" não some | Clique em **Reiniciar** |
| O botão **Instalar** está apagado | O Ollama está parado, ou essa versão já está instalada |
| "A página da biblioteca mudou de formato" | O site do Ollama mudou, e o aplicativo precisa ser atualizado. Instale pelo terminal: `ollama pull nome` |
| O bloco **GPU** não aparece | Só funciona com placas AMD que usam o driver `amdgpu` |
| Um agente não aparece na lista | Confira se ele está instalado: rode o nome dele (`opencode`, `claude` ou `codex`) no terminal |
