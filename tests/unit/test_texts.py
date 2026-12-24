from datetime import UTC, datetime, timedelta

import pytest

from tropeiro.domain.agent import Agent, Origin, origins_for, permissions_for, sessions_for
from tropeiro.domain.model import InstalledModel, LoadedModel
from tropeiro.domain.service import ServiceState
from tropeiro.ui import labels
from tropeiro.ui.formatting import describe_installed, describe_loaded

pytestmark = pytest.mark.unit

NOW = datetime(2026, 1, 15, 12, tzinfo=UTC)
GB = 1_000_000_000


@pytest.mark.parametrize(
    ("vram", "left", "text"),
    [
        (4 * GB, timedelta(minutes=4, seconds=50), "4,0 GB na GPU · sai em 4 min"),
        (GB, timedelta(days=9999), "4,0 GB, 25% na GPU · sem prazo para sair"),
        (0, timedelta(hours=2, minutes=59), "4,0 GB na RAM · sai em 2 h"),
        (0, timedelta(seconds=59), "4,0 GB na RAM · sai em menos de 1 min"),
        (0, timedelta(0), "4,0 GB na RAM · sendo liberado"),
        (0, None, "4,0 GB na RAM · prazo desconhecido"),
    ],
)
def test_loaded_model(vram, left, text):
    model = LoadedModel("a", 4 * GB, vram, NOW + left if left is not None else None)
    assert describe_loaded(model, NOW) == text


def test_model_without_size_does_not_divide_by_zero():
    assert LoadedModel("a", 0, 0, None).gpu_percent == 0


def test_installed_model():
    assert describe_installed(InstalledModel("a", 6 * GB, "9.0B")) == "6,0 GB em disco · 9.0B de parâmetros"
    assert describe_installed(InstalledModel("a", 6 * GB)) == "6,0 GB em disco"


@pytest.mark.parametrize(
    ("agent", "origin", "context", "excerpt"),
    [
        (Agent.CODEX, Origin.ACCOUNT, None, "enviado à OpenAI"),
        (Agent.CLAUDE, Origin.OLLAMA, 16384, "tem 16 mil tokens"),
        (Agent.CLAUDE, Origin.OLLAMA, None, "não define o contexto"),
    ],
)
def test_destination(agent, origin, context, excerpt):
    assert excerpt in labels.describe_destination(agent, origin, context)


def test_enough_context_is_not_mentioned():
    assert "recomendado" not in labels.describe_destination(Agent.CLAUDE, Origin.OLLAMA, 65536)


@pytest.mark.parametrize("agent", Agent)
def test_every_choice_has_a_text(agent):
    for origin in origins_for(agent):
        assert labels.name_origin(agent, origin)
        assert all(labels.describe_permission(agent, item) for item in permissions_for(agent, origin))
    assert all(labels.describe_session(agent, item) for item in sessions_for(agent))
    assert set(labels.SERVICE_STATES) == set(ServiceState)
