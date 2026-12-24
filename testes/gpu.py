from comum import *

espera(lambda: w.estado == "inactive")
import pathlib

ver("lê a GPU real", w.grupo_gpu.get_visible())
print("   ", w.linha_carga.get_subtitle(), w.linha_memoria.get_subtitle())
w.botao.emit("clicked")
espera(lambda: len(w.linhas) == 2 and not w.ocupado)
foto(w, "tela.png")
raiz = pathlib.Path(temporaria.name) / "placas"
raiz.mkdir()


def placa(n, **k):
    q = raiz / n / "device"
    q.mkdir(parents=True)
    [(q / a).write_text(f"{v}\n") for a, v in k.items()]
    return q


m.PLACAS = raiz
ver("sem placa compatível", m.achar_gpu() is None)
w.gpu = None
w.mostrar_gpu()
ver("GPU oculta sem placa", not w.grupo_gpu.get_visible())
placa("card0", gpu_busy_percent=1, mem_info_vram_used=1, mem_info_vram_total=512_000_000)
g = placa("card1", gpu_busy_percent=75, mem_info_vram_used=6_000_000_000, mem_info_vram_total=12_000_000_000)
w.gpu = m.achar_gpu()
ver("escolhe a placa com mais memória", w.gpu == g)
w.mostrar_gpu()
ver(
    "valores",
    w.linha_carga.get_subtitle() == "75%"
    and w.linha_memoria.get_subtitle() == "6,0 GB de 12,0 GB"
    and w.barra_memoria.get_fraction() == 0.5
    and w.barra_carga.get_fraction() == 0.75,
)
(g / "gpu_busy_percent").write_text("20")
ver("atualiza sozinha", espera(lambda: w.linha_carga.get_subtitle() == "20%"))
(g / "gpu_busy_percent").write_text("")
w.mostrar_gpu()
ver("leitura inválida some sem quebrar", not w.linha_carga.get_visible() and w.linha_memoria.get_visible())

terminar()
