from comum import *

espera(lambda: w.estado == "inactive")
ver("reiniciar oculto quando parado", not w.botao_reiniciar.get_visible())
ver(
    "chave desligada e utilizável",
    espera(lambda: w.chave.get_sensitive()) and not w.chave.get_active() and hab() == "disabled",
)
w.chave.set_active(True)
ver("chave bloqueada durante a mudança", not w.chave.get_sensitive() and not w.botao.get_sensitive())
ver(
    "ativa no systemd",
    espera(lambda: not w.ocupado and w.chave.get_sensitive() and hab() == "enabled") and w.chave.get_active(),
)
ver("não iniciou o serviço junto", not ativo())
sp.run(m.SYSTEMCTL + ["disable", "-q", m.SERVICO])
ver("percebe mudança externa", espera(lambda: not w.chave.get_active()) and not w.ocupado)
w.chave.set_active(True)
espera(lambda: not w.ocupado and w.chave.get_sensitive())
w.chave.set_active(False)
ver("desativa no systemd", espera(lambda: not w.ocupado and w.chave.get_sensitive() and hab() == "disabled"))
certo = m.SYSTEMCTL
real_exec = m.executar


def negar(c, f):
    if "enable" in c:
        c = ["sh", "-c", "echo Access denied >&2; exit 1"]
    real_exec(c, f)


m.executar = negar
w.chave.set_active(True)
ver(
    "senha negada devolve a chave",
    espera(lambda: not w.ocupado and w.chave.get_sensitive() and not w.chave.get_active())
    and hab() == "disabled",
)
m.executar = real_exec

terminar()
