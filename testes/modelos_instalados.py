import comum
from comum import *

espera(lambda: w.estado == "inactive")
assert m.API != real
ver("lista bloqueada com serviço parado", not w.linha_modelos.get_sensitive())
w.botao.emit("clicked")
espera(lambda: len(w.linhas) == 2 and not w.ocupado)
jan = lambda: next((x for x in Gtk.Window.list_toplevels() if isinstance(x, m.JanelaDeModelos)), None)
w.linha_modelos.emit("activated")
d = jan()
nomes = lambda: [l.get_title() for l in d.linhas]
ver("lista do maior para o menor", espera(lambda: nomes() == ["x<b>&y", "mimo-code:latest", "pequeno:1b"]))
print("   ", [l.get_subtitle() for l in d.linhas])
dlg = lambda: d.get_visible_dialog()
d.linhas[1].botao.emit("clicked")
espera(lambda: False, 0.4)
ver("modelo na memória não pode ser apagado", dlg() is None and not apagados)
principal = w
w = d
foto(w, "modelos.png")
w = principal
d.linhas[0].botao.emit("clicked")
ver(
    "pede confirmação",
    espera(lambda: dlg() is not None)
    and "x<b>&y (9,6 GB)" in dlg().get_body()
    and dlg().get_default_response() == "cancelar",
)
w = d
foto(w, "apagar.png")
w = principal
dlg().close()
ver("cancelar não apaga", espera(lambda: dlg() is None) and not apagados and len(I) == 3)
comum.falhar = True
d.linhas[0].botao.emit("clicked")
espera(lambda: dlg() is not None)
x = dlg()
x.emit("response", "apagar")
ver("botão bloqueado ao apagar", not d.linhas[0].botao.get_sensitive())
x.force_close()
ver(
    "erro mantém o modelo",
    espera(lambda: not d.apagando and d.linhas[0].botao.get_sensitive())
    and len(nomes()) == 3
    and len(I) == 3,
)
comum.falhar = False
espera(lambda: dlg() is None)
d.linhas[0].botao.emit("clicked")
espera(lambda: dlg() is not None)
x = dlg()
x.emit("response", "apagar")
x.force_close()
ver(
    "apaga só o escolhido",
    espera(lambda: nomes() == ["mimo-code:latest", "pequeno:1b"])
    and apagados[-1] == ("/api/delete", {"model": "x<b>&y"}),
)
I.clear()
d.carregar()
ver("lista vazia", espera(lambda: d.grupo.get_description() == "Nenhum modelo instalado."))
certo = m.API
m.API = "http://127.0.0.1:9"
d.carregar()
ver("API fora do ar aparece", espera(lambda: "Não foi possível" in d.grupo.get_description()))
d.close()
m.API = real
d = m.JanelaDeModelos(w)
ver("lista os modelos reais (só leitura)", espera(lambda: len(d.linhas) > 0))
print("   ", nomes())
m.API = certo
d.close()

terminar()
