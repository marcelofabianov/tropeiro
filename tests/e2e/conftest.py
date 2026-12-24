import pytest

from tropeiro.infrastructure.agent_launcher import extend_path


@pytest.fixture(autouse=True, scope="session")
def programs_in_path():
    extend_path()
