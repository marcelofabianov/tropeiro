# Guia do Ollama Monitor

Como usar cada parte do aplicativo. As imagens usam modelos de exemplo.

- [Ligar e desligar o Ollama](#ligar-e-desligar-o-ollama)
- [Liberar a memória](#liberar-a-memória)
- [Apagar modelos que você não usa](#apagar-modelos-que-você-não-usa)
- [Abrir o opencode](#abrir-o-opencode)
- [Ver os logs](#ver-os-logs)
- [Problemas comuns](#problemas-comuns)

## Ligar e desligar o Ollama

Abra o **Ollama Monitor** pelo menu do GNOME. O título mostra o estado do serviço. Se ele estiver parado, clique em **Iniciar** e digite a sua senha.

<img src="docs/imagens/parado.png" width="300" alt="Janela com o serviço parado e o botão Iniciar">

Com o Ollama ligado, a janela mostra também o uso da GPU e os modelos na memória.

<img src="docs/imagens/principal.png" width="300" alt="Janela com o serviço em execução">

- **Parar:** desliga o Ollama e libera toda a memória que ele usa.
- **Reiniciar:** desliga e liga de novo. Ajuda quando ele trava.
- **Ligar junto com o computador:** ativa ou desativa a inicialização automática. Não liga nem desliga o Ollama na hora.

Se houver um modelo na memória, o aplicativo confirma antes de parar ou reiniciar, porque uma resposta em andamento seria cortada.

<img src="docs/imagens/confirmar-parada.png" width="300" alt="Confirmação antes de parar o Ollama">

## Liberar a memória

Em **Modelos na memória**, cada linha mostra quanto o modelo ocupa e em quanto tempo ele sai sozinho.

Clique em **Liberar** para tirá-lo da memória agora. O Ollama continua ligado, o modelo continua instalado e não é preciso senha. Se ele estiver respondendo, sai quando terminar.

## Apagar modelos que você não usa

1. Clique em **Modelos instalados**. A lista vai do maior para o menor.

   <img src="docs/imagens/modelos-instalados.png" width="380" alt="Lista de modelos instalados, cada um com uma lixeira">

2. Clique na lixeira do modelo e confirme em **Apagar**.

   <img src="docs/imagens/apagar-modelo.png" width="380" alt="Confirmação antes de apagar um modelo">

**Apagar não tem volta:** para usar o modelo de novo, será preciso baixá-lo ou criá-lo outra vez.

- Só dá para apagar modelos parados. Se ele estiver na memória, clique antes em **Liberar** na janela principal.
- O espaço liberado pode ser menor do que o tamanho mostrado, porque modelos derivados um do outro compartilham arquivos.

## Abrir o opencode

1. Clique em **Abrir o opencode**.

   <img src="docs/imagens/opencode.png" width="380" alt="Escolha de modelo, raciocínio, permissões e pasta">

2. Escolha o modelo, o raciocínio, as permissões e a pasta do projeto.
3. Clique em **Abrir**. O opencode abre no terminal, já nessa pasta.

**Raciocínio:** mostra só o que o modelo aceita. Alguns apenas ligam e desligam; outros têm níveis, como baixo e alto.

**Só modelos locais:** aberto por aqui, o opencode só enxerga os modelos do seu Ollama, para o seu código não ir parar em um modelo da nuvem. Para usar outros provedores, abra o opencode direto no terminal.

**Permissões:**

| Opção | O que o modelo pode fazer |
|---|---|
| Padrão do opencode | Segue o seu `opencode.json`. Sem regras lá, edita e executa comandos **sem perguntar** |
| Perguntar antes | Pede a sua aprovação para editar arquivos e executar comandos |
| Somente leitura | Lê e pesquisa, mas não edita nem executa comandos |
| Aprovar tudo | Nunca pergunta. Só respeita o que estiver negado |

Na dúvida, use **Perguntar antes**.

As escolhas ficam salvas. Para repeti-las sem abrir a janela, clique com o botão direito no ícone do aplicativo e escolha **Abrir o opencode**.

## Ver os logs

Clique em **Ver logs** para ler até 200 linhas recentes. A seta circular atualiza a lista.

<img src="docs/imagens/logs.png" width="640" alt="Janela com os logs do Ollama">

As consultas que o próprio aplicativo faz ao Ollama (`/api/ps`) não aparecem nessa janela.

## Problemas comuns

| O que acontece | O que fazer |
|---|---|
| O estado é **Falhou** | Abra **Ver logs** para ver o motivo e clique em **Iniciar** |
| **Modelos instalados** e **Abrir o opencode** estão apagados | O Ollama está parado: clique em **Iniciar** |
| "Aguardando a resposta do Ollama…" não some | Clique em **Reiniciar** |
| O bloco **GPU** não aparece | Só funciona com placas AMD que usam o driver `amdgpu` |
| "O opencode não foi encontrado" | Instale o opencode no PATH ou em `~/.opencode/bin` |
