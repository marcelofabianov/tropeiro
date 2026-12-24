import pytest

from tropeiro.domain.agent import Agent
from tropeiro.domain.model import ModelDetails
from tropeiro.domain.reasoning import ollama_efforts

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("details", "agent", "efforts"),
    [
        (ModelDetails(), Agent.CLAUDE, (None,)),
        (ModelDetails(True, (False, True)), Agent.OPENCODE, (None, "none", "on")),
        (ModelDetails(True, ("low", True, "high", "max")), Agent.CODEX, (None, "low", "high", "max")),
        (ModelDetails(True), Agent.CODEX, (None, "none", "low", "medium", "high")),
        (ModelDetails(True, ("low", "turbo")), Agent.CLAUDE, (None, "low")),
    ],
    ids=["no reasoning", "on and off", "named", "Ollama without metadata", "only what claude accepts"],
)
def test_efforts_of_a_local_model(details, agent, efforts):
    assert ollama_efforts(details, agent) == efforts
