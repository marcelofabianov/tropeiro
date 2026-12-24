# Tropeiro

Janela para GNOME que controla o serviço do Ollama e abre agentes de código (opencode, Claude Code e Codex) no terminal. Python, GTK 4 e libadwaita.

## Estrutura

| Pasta | O que tem | Pode importar |
|---|---|---|
| `tropeiro/domain/` | Regras: estados, modelos, níveis, permissões e o comando de cada agente | Só a biblioteca padrão |
| `tropeiro/infrastructure/` | systemd, API e biblioteca do Ollama, SQLite, GPU, logs, terminal e escolhas salvas | `domain` |
| `tropeiro/ui/` | Um arquivo por janela, textos (`labels.py`) e formatos (`formatting.py`) | `domain` e `infrastructure` |
| `tropeiro/app.py` | Linha de comando | Tudo |
| `tests/` | `unit`, `integration`, `e2e` e o apoio em `support` | Tudo |
| `scripts/` | Entrada do aplicativo e o que o `Makefile` chama | Tudo |

## Pilares

Quando duas regras puxarem para lados opostos, vence a que vem antes:

```
Segurança > Defesa > Fronteira de módulo > Contrato externo > Comportamento testado >
Design sólido > Clareza > Simplicidade > Sem repetição > Sem excesso > Domínio > Regra do Escoteiro
```

O que cada um significa aqui está em [`_docs/desenvolvimento/pilares.md`](_docs/desenvolvimento/pilares.md).

## Regras

### Código

1. **Fronteira:** as camadas só importam o que a tabela acima permite. Um teste reprova a violação.
2. **Funções** têm no máximo 30 linhas e uma responsabilidade. **Arquivos** têm no máximo 400 linhas. O mesmo teste reprova.
3. **Idioma:** código, comentários e testes em inglês. Texto da tela, documentação e commits em português.
4. **Textos dos valores do domínio** ficam em `ui/labels.py`, nunca no domínio nem na infraestrutura.
5. **Sem número mágico nem valor solto:** crie uma constante. Valor com poucas opções é `StrEnum`.
6. **Comentários** são exceção e explicam o porquê. Sem código comentado e sem `TODO` sem issue.
7. **Escolha inválida não existe:** `LaunchChoice` valida ao ser criada. Dado de fora (API, arquivo, `sysfs`) é lido com tolerância e nunca derruba a janela.

### Segurança

8. **Local fica local:** com origem `OLLAMA`, nenhum agente pode recorrer a um modelo da nuvem. Mudou o comando de um agente, rode `make test-e2e`.
9. **A nuvem é avisada:** com origem `ACCOUNT`, a janela diz para qual empresa o conteúdo do projeto vai.
10. **Modos sem proteção** (como `bypassPermissions`) não entram na lista de permissões.
11. **Confirmação** antes de interromper uma resposta ou apagar um modelo.
12. **Senha** é sempre pedida pelo sistema. O aplicativo não usa `sudo` nem guarda senha.
13. **As configurações dos agentes** não são alteradas: tudo vai por argumento ou variável daquela abertura.

### Testes

14. **O teste vem antes ou junto do código.** Correção de bug começa pelo teste que o reproduz.
15. **Grupos:** `unit` (sem processo, rede ou janela), `integration` (janelas, serviço temporário e API falsa) e `e2e` (agentes instalados, sem internet, e leitura de `ollama.com`).
16. **O Ollama real só é lido.** Nenhum teste inicia, para, instala ou apaga algo nele.
17. **Espere por condição** (`wait_until`), não por tempo. `let_pass` só serve para provar que algo não acontece.
18. **Cobertura mínima de 80%** no total.

### Git

19. **Git Flow:** nenhum commit direto em `main` ou `develop`. O nome da branch é em `kebab-case`, sem acento.

    | Branch | Sai de | Volta para | Para quê |
    |---|---|---|---|
    | `main` | — | — | O que foi lançado. Cada merge vira tag |
    | `develop` | `main` | — | Integração da próxima versão |
    | `feature/<nome>` | `develop` | `develop` | Funcionalidade, melhoria, correção não urgente ou tarefa técnica |
    | `release/<x.y.z>` | `develop` | `main` e `develop` | Fechar uma versão |
    | `hotfix/<nome>` | `main` | `main` e `develop` | Correção urgente do que foi lançado |

20. **Commits atômicos:** uma mudança lógica por commit, com os testes e a documentação dela. Cada um deixa `make check` passando.
21. **Conventional Commits** em português, sem atribuir autoria a uma IA: `feat: adiciona perfis`.
22. **`CHANGELOG.md`:** mudança que a pessoa percebe entra em **Não lançado**, no mesmo commit. Mudança só interna fica de fora.
23. **Versão:** SemVer, como descrito no `CHANGELOG.md`. Na `release/`, **Não lançado** vira a versão com a data e o número é atualizado em `pyproject.toml` e `uv.lock`. A tag `vX.Y.Z` é anotada e assinada, no merge em `main`.
24. **Commit, push, merge, PR, tag e release** só com a autorização do desenvolvedor para aquela ação.
25. **Hooks** não são pulados (`--no-verify`).

### Decisões

26. **Dependência, camada, permissão ou regra nova** é decidida pelo desenvolvedor, com opções e recomendação. A decisão fica em `_docs/adr/`.

## Comandos

`make help` lista todos. Antes de dizer que algo está pronto: `make check`.
