# Perfis

Guardam com um nome todas as escolhas de [Abrir agente](abrir-agente.md). [Como usar](../../GUIA.md#salvar-perfis).

| Funcionalidade | Como se comporta |
|---|---|
| Salvar | Sugere o nome da pasta |
| Substituir | Em **Abrir agente**, salvar com um nome que já existe troca o perfil, com aviso |
| Editar | O lápis abre todas as escolhas do perfil, com o nome. Salvar altera o mesmo perfil, e fechar sem salvar não muda nada |
| Abrir | Com um clique na janela principal ou pelo botão direito no ícone |
| Apagar | Pede confirmação. O projeto e as conversas continuam |

## Regras

- Cada perfil mostra o nome, o agente e o modelo. Um ícone de nuvem marca os da conta e diz para qual empresa o conteúdo vai.
- A pasta e o lugar onde abre aparecem ao passar o mouse.
- Editar nunca substitui outro perfil: um nome já usado é recusado.
- Se o agente, a pasta, uma pasta adicional, o modelo ou o raciocínio do perfil não existir mais, a edição avisa.
- Com o Ollama parado, a edição de um perfil local mantém o modelo dele.
- No menu do ícone, os que usam a nuvem têm "(nuvem)" ao lado.
- Abrir um perfil o torna a última abertura. Editar, não.
- Salvar, editar e apagar atualizam também o menu do ícone.
- Perfil local precisa do Ollama ligado. A janela principal verifica isso, mas o menu do ícone não.
- O nome tem até 40 caracteres. Maiúsculas não diferenciam um perfil do outro.

## No código

`domain/profile.py`, `infrastructure/profile_store.py`, `ui/profiles_group.py`, `ui/profile_window.py` e `ui/profile_dialog.py`. Testes em `tests/integration/test_profiles.py`, `tests/integration/test_profile_window.py` e `tests/unit/test_profile.py`.
