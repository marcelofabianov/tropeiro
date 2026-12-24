"""Only reads the real Ollama of this computer."""

import subprocess

import pytest

from tests.support.gtk import wait_until
from tropeiro.domain.service import ServiceState
from tropeiro.infrastructure.journal import ServiceJournal
from tropeiro.infrastructure.ollama_api import OllamaApi
from tropeiro.infrastructure.systemd import OLLAMA_UNIT, SystemdService

pytestmark = pytest.mark.e2e

POLLING = '"/api/ps"'


@pytest.fixture(autouse=True)
def needs_ollama():
    command = ["systemctl", "is-active", "--quiet", OLLAMA_UNIT]
    if subprocess.run(command, check=False).returncode:
        pytest.skip("the real Ollama is not running")


def answer_of(read):
    answers = []
    read(lambda *answer: answers.append(answer))
    assert wait_until(lambda: answers)
    return answers[0]


def test_reads_state_and_models():
    assert answer_of(SystemdService().read_status)[0].state is ServiceState.ACTIVE
    api = OllamaApi()
    assert answer_of(api.list_loaded)[1] is None
    installed, _ = answer_of(api.list_installed)
    assert installed
    details, error = answer_of(lambda on_answer: api.read_details(installed[0].name, on_answer))
    assert error is None
    assert details is not None


def test_reads_the_log_without_our_polling():
    result = answer_of(ServiceJournal().read)[0]
    assert result.ok
    assert result.output
    assert POLLING not in result.output
