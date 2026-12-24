import pytest

from tests.support.fake_ollama import FakeOllama


def pytest_addoption(parser):
    parser.addoption("--shard", default="1/1", help="runs part N of M, as in 2/6")


def pytest_collection_modifyitems(config, items):
    part, total = map(int, config.getoption("--shard").split("/"))
    # Tests of a file in e2e share the programs that they open, so they stay together.
    files = sorted({item.path for item in items})
    items[:] = [
        item
        for position, item in enumerate(items)
        if (files.index(item.path) if item.get_closest_marker("e2e") else position) % total == part - 1
    ]


@pytest.fixture
def ollama():
    server = FakeOllama()
    yield server
    server.close()
