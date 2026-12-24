from comum import *

espera(lambda: w.estado == "inactive")
sp.run(m.SYSTEMCTL + ["start", m.SERVICO])
ver("percebe início externo", espera(lambda: w.estado == "active" and len(w.linhas) == 2))
sp.run(m.SYSTEMCTL + ["stop", m.SERVICO])
ver("percebe parada externa", espera(lambda: w.estado == "inactive" and not w.linhas))
certo = m.SERVICO
m.SERVICO = "nao-existe-teste.service"
w.executar_acao("start")
ver("erro do systemd volta ao estado real", espera(lambda: not w.ocupado and w.estado == "inactive"))
m.SERVICO = certo
espera(lambda: False, 0.3)
srv.shutdown()
srv.server_close()
w.botao.emit("clicked")
espera(lambda: w.estado == "active")
espera(lambda: False, 1)
ver("API fora do ar não quebra", w.modelos is None and w.grupo.get_visible())
w.botao.emit("clicked")
ver("API fora do ar pede confirmação", espera(lambda: w.get_visible_dialog() is not None))
w.get_visible_dialog().force_close()
m.API = real
m.SYSTEMCTL = ["systemctl"]
m.SERVICO = "ollama.service"
w.consultar()
ver("lê o Ollama real", espera(lambda: w.estado == "active" and w.modelos is not None))
print("   ", [l.get_subtitle() for l, _ in w.linhas.values()])
terminar()
