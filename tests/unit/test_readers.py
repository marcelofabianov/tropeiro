"""What comes from outside: systemd, Ollama, Codex, sysfs, the log and the saved file."""

import json
import os

import pytest

from tropeiro.domain.agent import Agent, Origin, Permission, Session
from tropeiro.domain.launch import LaunchChoice
from tropeiro.domain.model import InstalledModel, ModelDetails
from tropeiro.domain.service import ServiceState, ServiceStatus
from tropeiro.infrastructure import agent_launcher
from tropeiro.infrastructure.choice_store import ChoiceStore
from tropeiro.infrastructure.codex_catalog import parse_catalog
from tropeiro.infrastructure.gpu import Gpu, GpuUsage
from tropeiro.infrastructure.journal import SHOWN_LINES, without_polling
from tropeiro.infrastructure.ollama_api import parse_details, parse_installed, parse_loaded
from tropeiro.infrastructure.systemd import parse_status

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("output", "state", "boot"),
    [
        ("ActiveState=active\nUnitFileState=enabled", ServiceState.ACTIVE, True),
        ("ActiveState=failed\nUnitFileState=disabled", ServiceState.FAILED, False),
        ("ActiveState=reloading\nUnitFileState=static", ServiceState.UNKNOWN, None),
        ("", ServiceState.UNKNOWN, None),
    ],
)
def test_service_status(output, state, boot):
    assert parse_status(output) == ServiceStatus(state, boot)


def test_ollama_answers():
    listed = {"models": [{"name": "a", "size": 5, "details": {"parameter_size": "9B"}}, {"name": "b"}]}
    assert parse_installed(listed) == [InstalledModel("a", 5, "9B"), InstalledModel("b", 0)]
    assert parse_installed({"models": None}) == []
    loaded = parse_loaded({"models": [{"name": "a", "size": 4, "size_vram": 1, "expires_at": "?"}]})[0]
    assert (loaded.gpu_percent, loaded.expires_at) == (25, None)


def test_model_details():
    answer = {
        "capabilities": ["thinking"],
        "thinking": {"values": [False, True]},
        "parameters": "temperature 0.6\nnum_ctx                        65536",
    }
    assert parse_details(answer) == ModelDetails(True, (False, True), 65536)
    assert parse_details({}) == ModelDetails()


def test_codex_catalog():
    levels = [{"effort": "low"}, {"effort": "ultra"}]
    shown = {"slug": "gpt-a", "display_name": "GPT-A", "visibility": "list"}
    models = [{**shown, "supported_reasoning_levels": levels}, {"slug": "x", "visibility": "hide"}]
    default, account = parse_catalog(json.dumps({"models": models}))
    assert default.id is None
    assert (account.id, account.name, account.efforts) == ("gpt-a", "GPT-A", (None, "low", "ultra"))


@pytest.mark.parametrize("output", ["erro", "{}", "[]", '{"models": [1]}'])
def test_broken_codex_catalog_leaves_the_default(output):
    assert [model.id for model in parse_catalog(output)] == [None]


def test_log_hides_only_our_polling():
    polling = '[GIN] | 200 | GET      "/api/ps"'
    lines = [f"line {number}" for number in range(SHOWN_LINES + 5)]
    shown = without_polling("\n".join([polling, *lines, polling])).splitlines()
    assert shown == lines[-SHOWN_LINES:]


def add_card(cards, name, **values):
    device = cards / name / "device"
    device.mkdir(parents=True)
    for file, value in values.items():
        (device / file).write_text(f"{value}\n")
    return device


def test_gpu_with_the_most_memory(tmp_path):
    assert Gpu(tmp_path).read() == GpuUsage()
    add_card(tmp_path, "card0", gpu_busy_percent=1, mem_info_vram_used=1, mem_info_vram_total=512)
    add_card(tmp_path, "card1", gpu_busy_percent="", mem_info_vram_used=6, mem_info_vram_total=1200)
    assert Gpu(tmp_path).read() == GpuUsage(None, 6, 1200)


def test_store_keeps_the_choice_of_each_agent(tmp_path):
    store = ChoiceStore(tmp_path / "new" / "agent.json")
    claude = LaunchChoice(
        Agent.CLAUDE, Origin.OLLAMA, "/a", "q:1", "high", Permission.PLAN, Session.PICK, 65536
    )
    codex = LaunchChoice(Agent.CODEX, Origin.ACCOUNT, "/b")
    store.save(claude)
    store.save(codex)
    assert store.load().last == codex
    assert store.load().by_agent == {Agent.CLAUDE: claude, Agent.CODEX: codex}


@pytest.mark.parametrize(
    "content",
    ["", "{}", "[]", '{"last_agent": "x", "choices": []}', '{"last_agent": "claude", "choices": [1]}'],
)
def test_broken_store_is_ignored(tmp_path, content):
    file = tmp_path / "agent.json"
    file.write_text(content)
    assert ChoiceStore(file).load().last is None


def test_path_gains_the_folders_of_the_programs(tmp_path, monkeypatch):
    for folder in (".local/bin", ".nvm/versions/node/v9.1.0/bin", ".nvm/versions/node/v22.0.0/bin"):
        (tmp_path / folder).mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PATH", "/usr/bin")
    agent_launcher.extend_path()
    agent_launcher.extend_path()
    added = [folder.removeprefix(f"{tmp_path}/") for folder in os.environ["PATH"].split(":")]
    nodes = [".nvm/versions/node/v22.0.0/bin", ".nvm/versions/node/v9.1.0/bin"]
    assert added == ["/usr/bin", ".local/bin", *nodes]
