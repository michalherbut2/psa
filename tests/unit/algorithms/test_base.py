"""Behaviour of the timed solve wrapper."""

import numpy
import pytest

from binpack.algorithms.base import Algorithm, run_algorithm
from binpack.model import Instance
from binpack.shared.rng import make_rng
from binpack.solution import Solution

SEED = 2024
INSTANCE = Instance(name="instance", nodes=(), containers=())
SOLVED = Solution(assignments=(), unassigned=())
ERROR = RuntimeError("boom")


class RecordingAlgorithm(Algorithm):
    """A solver that records the generators it receives."""

    name = "recording"

    def __init__(self) -> None:
        self.rngs: list[numpy.random.Generator] = []

    def solve(self, instance: Instance, rng: numpy.random.Generator) -> Solution:
        """Record the generator and return a fixed solution."""
        self.rngs.append(rng)
        return SOLVED


class RaisingAlgorithm(Algorithm):
    """A solver whose solve always fails."""

    name = "raising"

    def solve(self, instance: Instance, rng: numpy.random.Generator) -> Solution:
        """Raise the module error."""
        raise ERROR


def test_run_algorithm_records_the_algorithm_seed_and_solution() -> None:
    result = run_algorithm(RecordingAlgorithm(), INSTANCE, SEED)

    assert result.algorithm == "recording"
    assert result.seed == SEED
    assert result.solution == SOLVED
    assert result.runtime_seconds >= 0.0


def test_run_algorithm_hands_the_solver_a_generator_seeded_from_the_seed() -> None:
    algorithm = RecordingAlgorithm()

    run_algorithm(algorithm, INSTANCE, SEED)

    assert algorithm.rngs[0].random() == make_rng(SEED).random()


def test_run_algorithm_measures_the_solve_with_the_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    readings = iter([10.0, 10.25])
    monkeypatch.setattr("binpack.shared.timing.perf_counter", lambda: next(readings))

    result = run_algorithm(RecordingAlgorithm(), INSTANCE, SEED)

    assert result.runtime_seconds == 0.25


def test_run_algorithm_propagates_a_solver_exception() -> None:
    with pytest.raises(RuntimeError) as excinfo:
        run_algorithm(RaisingAlgorithm(), INSTANCE, SEED)

    assert excinfo.value is ERROR
