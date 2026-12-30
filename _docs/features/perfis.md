# Perfis

Guardam com um nome todas as escolhas de [Abrir agente](abrir-agente.md). [Como usar](../../GUIA.md#salvar-perfis).

| Funcionalidade | Como se comporta |
|---|---|
| Salvar | Sugere o nome da pasta |
| Substituir | Salvar com um nome que já existe troca o perfil, com aviso |
| Abrir | Com um clique na janela principal ou pelo botão direito no ícone |
| Apagar | Pede confirmação. O projeto e as conversas continuam |

## Regras

- Cada perfil mostra o agente, o modelo, a pasta, se é local ou da nuvem e, se não for automático, onde abre.
- No menu do ícone, os que usam a nuvem têm "(nuvem)" ao lado.
- Abrir um perfil o torna a última abertura.
- Perfil local precisa do Ollama ligado. A janela principal verifica isso, mas o menu do ícone não.
- O nome tem até 40 caracteres. Maiúsculas não diferenciam um perfil do outro.

## No código

`domain/profile.py`, `infrastructure/profile_store.py`, `ui/profiles_group.py` e `ui/profile_dialog.py`. Testes em `tests/integration/test_profiles.py` e `tests/unit/test_profile.py`.
