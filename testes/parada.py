from comum import *

espera(lambda: w.estado == "inactive")
w.botao.emit("clicked")
ver("bloqueia clique duplo", not w.botao.get_sensitive())
espera(lambda: w.estado == "active" and len(w.linhas) == 2)
w.botao.emit("clicked")
espera(lambda: w.get_visible_dialog() is not None)
w.get_visible_dialog().emit("response", "stop")
ver(
    "confirmar para",
    espera(lambda: w.estado == "inactive" and not w.ocupado) and not ativo() and not w.linhas,
)
espera(lambda: w.get_visible_dialog() is None, 1)
if w.get_visible_dialog():
    w.get_visible_dialog().force_close()
M.clear()
w.botao.emit("clicked")
ver("ativo sem modelos", espera(lambda: w.estado == "active" and w.modelos == []))
foto(w, "vazio.png")
w.botao.emit("clicked")
ver("sem modelos para direto", espera(lambda: w.estado == "inactive" and not w.ocupado) and not ativo())
terminar()
