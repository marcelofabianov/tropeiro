# ADR 006: onde o agente abre

**Situação:** aceita em 30/12/2026.

## Contexto

O agente abria no primeiro terminal encontrado. O desenvolvedor pediu para escolher, incluindo programas com terminal próprio e voltados a agentes. Em servidores temporários do Herdr 0.9.1 e do Orca 1.4.313, verificamos:

- os dois criam um terminal em uma pasta e rodam nele o comando que receberem;
- o servidor do Herdr continua rodando sem janela, e o agente abriria onde ninguém vê;
- o Orca só abre terminais em pastas cadastradas nele;
- o VS Code e o Cursor não têm opção de linha de comando para rodar algo no terminal interno.

## Decisão

1. O lugar faz parte de `LaunchChoice`, e por isso fica salvo por agente e em cada perfil. Quem já usava continua em **Automático**.
2. Todos os lugares recebem o mesmo comando: a entrada do Tropeiro, que vira o agente. As proteções do modelo local e das permissões não dependem do lugar.
3. No Herdr, o agente abre em uma aba nova. Sem janela aberta, o Tropeiro abre antes o Herdr em um terminal.
4. No Orca, a pasta que falta é cadastrada. A janela avisa antes. As variáveis que apontam para um Orca de outro computador são retiradas.
5. Se o lugar escolhido sumiu ou não responde, o agente não abre em outro: a janela explica.
6. O VS Code fica para outra entrega, com uma extensão própria.

## Alternativas

- **Usar o início de agentes do Herdr e do Orca:** o Orca decide sozinho se abre como conversa ou terminal, e as variáveis do modelo local poderiam se perder.
- **Tarefa automática no VS Code:** pede permissão em cada pasta e só roda ao abri-la.
- **Abrir em outro lugar quando o escolhido falha:** esconderia o problema.

## Consequências

- Abrir pode levar segundos. O trabalho roda fora da janela, que mostra **Abrindo…**.
- Dependemos dos comandos do Herdr e do Orca. Os testes usam programas falsos e não percebem se eles mudarem.
- O Herdr aberto por outro nome de sessão conta como fechado: o Tropeiro usa a sessão padrão.
