import pytest

from tropeiro.domain.fitness import Fitness, Hardware, estimate_file, find_best_fit, rate_file
from tropeiro.infrastructure.gpu import Gpu
from tropeiro.infrastructure.hardware import read_hardware
from tropeiro.ui.labels import describe_best_fit, describe_fitness, explain_fitness

pytestmark = pytest.mark.unit

GB = 1_000_000_000
COMPUTER = Hardware(ram_bytes=33 * GB, vram_bytes=13 * GB)  # usable: 11.7 GB and 26.4 GB


@pytest.mark.parametrize(
    ("file_gb", "fitness"),
    [
        (5.8, Fitness.COMFORTABLE),
        (5.9, Fitness.GOOD),
        (9.7, Fitness.GOOD),
        (9.8, Fitness.REASONABLE),
        (16.2, Fitness.REASONABLE),
        (16.3, Fitness.SLOW),
        (26.9, Fitness.SLOW),
        (27.1, Fitness.AT_THE_LIMIT),
        (31.7, Fitness.AT_THE_LIMIT),
        (31.8, Fitness.DOES_NOT_RUN),
    ],
)
def test_limits_of_each_grade(file_gb, fitness):
    assert rate_file(file_gb * GB, COMPUTER) is fitness


@pytest.mark.parametrize(
    ("file_gb", "fitness"),
    [(1, Fitness.SLOW), (20, Fitness.AT_THE_LIMIT), (23, Fitness.DOES_NOT_RUN)],
)
def test_without_a_gpu_everything_is_slow(file_gb, fitness):
    assert rate_file(file_gb * GB, Hardware(ram_bytes=33 * GB)) is fitness


@pytest.mark.parametrize(
    ("size", "file_gb"),
    [("8b", 5.2), ("270m", 0.1755), ("8x7b", 36.4), ("e4b", 7.8), ("1.5b", 0.975), ("latest", None)],
)
def test_file_estimate(size, file_gb):
    assert estimate_file(size) == (file_gb and pytest.approx(file_gb * GB))


@pytest.mark.parametrize(
    ("sizes", "text"),
    [
        (("4b", "8b", "14b", "70b"), "5 · até 8b"),
        (("14b",), "4 · 14b"),
        (("70b", "405b"), "0 · não roda"),
        ((), "—"),
    ],
)
def test_grade_of_a_model_is_the_best_of_its_sizes(sizes, text):
    assert describe_best_fit(find_best_fit(sizes, COMPUTER), len(sizes) > 1) == text


def test_texts():
    assert describe_fitness(Fitness.GOOD) == "4 · cabe na GPU"
    assert "GPU de 13,0 GB e 33,0 GB de memória: 5 folgado" in explain_fitness(COMPUTER)
    assert "sem GPU compatível" in explain_fitness(Hardware(GB))
    assert "Sem nota" in explain_fitness(None)


def test_reads_the_memory(tmp_path):
    file = tmp_path / "meminfo"
    gpu = Gpu(tmp_path)
    assert read_hardware(gpu, file) is None
    file.write_text("other\n")
    assert read_hardware(gpu, file) is None
    file.write_text("MemTotal:       32734796 kB\nMemFree: 1 kB\n")
    assert read_hardware(gpu, file) == Hardware(32734796 * 1024, 0)
