from comum import *

espera(lambda: w.estado == "inactive")
w.botao.emit("clicked")
espera(lambda: w.estado == "active" and len(w.linhas) == 2 and not w.ocupado)
foto(w, "tela.png")
p1 = pid()
w.botao_reiniciar.emit("clicked")
ver(
    "reiniciar pede confirmação",
    espera(lambda: w.get_visible_dialog() is not None)
    and w.get_visible_dialog().get_heading() == "Reiniciar o Ollama?"
    and pid() == p1,
)
w.get_visible_dialog().close()
espera(lambda: w.get_visible_dialog() is None)
ver("cancelar não reinicia", pid() == p1 and not w.ocupado)
w.botao_reiniciar.emit("clicked")
espera(lambda: w.get_visible_dialog() is not None)
d = w.get_visible_dialog()
d.emit("response", "restart")
ver("mostra Reiniciando", w.estado == "reiniciando" and not w.botao_reiniciar.get_sensitive())
d.force_close()
ver("reinicia de fato", espera(lambda: w.estado == "active" and not w.ocupado) and pid() not in (p1, "0"))
M.clear()
espera(lambda: w.modelos == [])
p2 = pid()
w.botao_reiniciar.emit("clicked")
ver(
    "sem modelos reinicia direto",
    espera(lambda: not w.ocupado and w.estado == "active" and pid() not in (p2, "0")),
)
txt = lambda d: d.texto.get_buffer().get_property("text")
logs = lambda: next((x for x in Gtk.Window.list_toplevels() if isinstance(x, m.JanelaDeLogs)), None)
w.linha_logs.emit("activated")
ver("logs do serviço", espera(lambda: logs() is not None and "linha de teste" in txt(logs())))
logs().close()
m.JOURNALCTL = ["journalctl", "--opcao-invalida"]
d = m.JanelaDeLogs(w)
ver("erro ao ler logs aparece", espera(lambda: "Não foi possível" in txt(d)))
d.close()
m.JOURNALCTL = ["journalctl"]
m.SERVICO = "ollama.service"
d = m.JanelaDeLogs(w)
d.present()
ver("logs reais do Ollama", espera(lambda: "ollama" in txt(d)))
a = d.posicao
nofim = lambda: (
    a.get_upper() > a.get_page_size() + 100 and a.get_value() + a.get_page_size() >= a.get_upper() - 2
)
cru = sp.run(
    ["journalctl", "-u", "ollama.service", "-n", "5000", "--no-pager", "-q"], capture_output=True, text=True
).stdout.splitlines()
ls = txt(d).splitlines()
ver(
    "logs sem /api/ps e com o resto",
    any('"/api/ps"' in l for l in cru)
    and not any('"/api/ps"' in l for l in ls)
    and 100 < len(ls) <= 200
    and set(ls) <= set(cru),
)
espera(lambda: False, 1.5)
ver("logs abrem no fim", nofim())
principal = w
w = d
foto(w, "logs.png")
w = principal
a.set_value(100)
espera(lambda: False, 0.5)
ver("rolar para cima não é desfeito", abs(a.get_value() - 100) < 2)
d.atualizar.emit("clicked")
espera(lambda: d.atualizar.get_sensitive())
espera(lambda: False, 1)
ver("atualizar volta ao fim", nofim())
d.close()

terminar()
