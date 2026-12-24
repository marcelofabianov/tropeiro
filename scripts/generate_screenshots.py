"""Rebuilds the images of GUIA.md with invented data, without touching the real Ollama."""

import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.support.fake_ollama import FakeOllama, loaded  # noqa: E402
from tests.support.gtk import find_window, save_screenshot, wait_until  # noqa: E402
from tests.support.user_unit import SYSTEMCTL, UserUnit  # noqa: E402
from tropeiro.domain.agent import Agent, Origin, Permission  # noqa: E402
from tropeiro.infrastructure.choice_store import ChoiceStore  # noqa: E402
from tropeiro.infrastructure.gpu import Gpu  # noqa: E402
from tropeiro.infrastructure.journal import ServiceJournal  # noqa: E402
from tropeiro.infrastructure.ollama_api import OllamaApi  # noqa: E402
from tropeiro.infrastructure.systemd import SystemdService  # noqa: E402
from tropeiro.ui import agent_window  # noqa: E402
from tropeiro.ui.application import Application  # noqa: E402
from tropeiro.ui.log_window import LogWindow  # noqa: E402
from tropeiro.ui.main_window import Backend, MainWindow  # noqa: E402
from tropeiro.ui.models_window import ModelsWindow  # noqa: E402

IMAGES = ROOT / "_docs" / "imagens"
FOLDER = "/home/voce/projetos/meu-site"
MODEL = "qwen3:8b"
INSTALLED = (  # (name, size, parameters)
    ("gpt-oss:20b", 13_800_000_000, "20.9B"),
    (MODEL, 5_200_000_000, "8.2B"),
    ("gemma3:4b", 3_300_000_000, "4.3B"),
    ("llama3.2:3b", 2_000_000_000, "3.2B"),
)
GPU = {
    "gpu_busy_percent": 62,
    "mem_info_vram_used": 10_900_000_000,
    "mem_info_vram_total": 12_900_000_000,
}
LOG = """jan 15 09:00:01 computador systemd[1]: Started ollama.service - Ollama Service.
jan 15 09:00:01 computador ollama[1000]: level=INFO msg="Listening on 127.0.0.1:11434"
jan 15 09:00:01 computador ollama[1000]: level=INFO msg="inference compute" library=ROCm
jan 15 09:02:10 computador ollama[1000]: [GIN] | 200 | 2.71ms | 127.0.0.1 | GET "/api/tags"
jan 15 09:02:18 computador ollama[1000]: [GIN] | 200 | 7.84s | 127.0.0.1 | POST "/v1/chat/completions"
"""


def example_ollama() -> FakeOllama:
    return FakeOllama(
        loaded=[loaded(MODEL, 290, 6_100_000_000), loaded("gemma3:4b", 100, 4_300_000_000)],
        installed=[
            {"name": name, "size": size, "details": {"parameter_size": parameters}}
            for name, size, parameters in INSTALLED
        ],
        details={
            MODEL: {
                "capabilities": ["thinking"],
                "thinking": {"values": [False, True]},
                "parameters": "num_ctx 65536",
            }
        },
    )


def example_backend(folder: Path, unit: UserUnit, ollama: FakeOllama) -> Backend:
    device = folder / "cards/card0/device"
    device.mkdir(parents=True)
    for name, value in GPU.items():
        (device / name).write_text(str(value))
    (folder / "log.txt").write_text(LOG)
    return Backend(
        service=SystemdService(unit.name, SYSTEMCTL),
        journal=ServiceJournal(unit.name, ("sh", "-c", f"cat '{folder}/log.txt'")),
        api=OllamaApi(ollama.url),
        gpu=Gpu(folder / "cards"),
        store=ChoiceStore(folder / "agent.json"),
    )


def require(condition: Callable[[], object]) -> None:
    if not wait_until(condition):
        sys.exit("A janela não chegou ao estado esperado.")


def capture_dialog(window: MainWindow | ModelsWindow, image: str) -> None:
    require(lambda: window.get_visible_dialog() is not None)
    save_screenshot(window, IMAGES / image)
    window.get_visible_dialog().force_close()


def capture_service(window: MainWindow) -> None:
    require(lambda: window.boot_switch.get_active() and window.boot_switch.get_sensitive())
    save_screenshot(window, IMAGES / "parado.png")
    window.toggle_button.emit("clicked")
    require(lambda: window.loaded.rows and not window.busy)
    save_screenshot(window, IMAGES / "principal.png")
    window.toggle_button.emit("clicked")
    capture_dialog(window, "confirmar-parada.png")


def capture_models(window: MainWindow) -> None:
    window.models_row.emit("activated")
    models = find_window(ModelsWindow)
    require(lambda: models.rows)
    save_screenshot(models, IMAGES / "modelos-instalados.png")
    models.rows["llama3.2:3b"][1].emit("clicked")
    capture_dialog(models, "apagar-modelo.png")
    models.close()


def capture_agents(window: MainWindow) -> None:
    agent_window.installed_agents = lambda: list(Agent)
    window.agent_row.emit("activated")
    agents = find_window(agent_window.AgentWindow)

    def choose(row, value) -> None:
        row.set_selected(row.values.index(value))
        require(agents.open_button.get_sensitive)

    require(agents.open_button.get_sensitive)
    choose(agents.models, MODEL)
    choose(agents.efforts, "on")
    choose(agents.permissions, Permission.ASK)
    agents.directory_row.set_subtitle(FOLDER)
    save_screenshot(agents, IMAGES / "agente-local.png")
    choose(agents.agents, Agent.CLAUDE)
    choose(agents.origins, Origin.ACCOUNT)
    choose(agents.models, "opus")
    choose(agents.efforts, "high")
    choose(agents.permissions, Permission.PLAN)
    agents.directory_row.set_subtitle(FOLDER)
    save_screenshot(agents, IMAGES / "agente-conta.png")
    agents.close()


def capture_log(window: MainWindow) -> None:
    log = LogWindow(window, window.backend.journal)
    log.set_default_size(900, 260)
    log.present()
    require(log.reload_button.get_sensitive)
    save_screenshot(log, IMAGES / "logs.png")
    log.close()


def main() -> None:
    unit, ollama = UserUnit(), example_ollama()
    app = Application(application_id=None)
    app.register(None)
    try:
        with tempfile.TemporaryDirectory() as folder:
            unit.systemctl("enable", unit.name)
            window = MainWindow(app, example_backend(Path(folder), unit, ollama))
            window.present()
            for capture in (capture_service, capture_models, capture_agents, capture_log):
                capture(window)
            window.close()
    finally:
        unit.remove()
        ollama.close()
    print("Imagens geradas em", IMAGES)


if __name__ == "__main__":
    main()
