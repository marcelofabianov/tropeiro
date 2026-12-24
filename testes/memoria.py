import comum
from comum import *

ver("parado: sem lista", espera(lambda: w.estado == "inactive") and not w.grupo.get_visible())
w.botao.emit("clicked")
ver("inicia e lista 2 modelos", espera(lambda: w.estado == "active" and len(w.linhas) == 2))
foto(w, "lista.png")
sub = [l.get_subtitle() for l, _ in w.linhas.values()]
print("   ", sub)
ver("textos", sub == ["7,7 GB na GPU · sai em 4 min", "4,0 GB, 25% na GPU · sem prazo para sair"])
w.botao.emit("clicked")
ver("pede confirmação", espera(lambda: w.get_visible_dialog() is not None) and ativo())
foto(w, "dialogo.png")
d = w.get_visible_dialog()
d.close()
ver("cancelar mantém ligado", espera(lambda: w.get_visible_dialog() is None) and not w.ocupado and ativo())
comum.falhar = True
w.linhas["a<b>&c:7b"][1].emit("clicked")
ver(
    "erro ao liberar reabilita o botão",
    espera(lambda: not w.liberando and w.linhas["a<b>&c:7b"][1].get_sensitive()) and len(w.linhas) == 2,
)
comum.falhar = False
w.linhas["mimo-code:latest"][1].emit("clicked")
ver("libera só o escolhido", espera(lambda: list(w.linhas) == ["a<b>&c:7b"]) and ativo())
ver("pedido certo", pedidos[-1] == ("/api/generate", {"model": "mimo-code:latest", "keep_alive": 0}))
terminar()
