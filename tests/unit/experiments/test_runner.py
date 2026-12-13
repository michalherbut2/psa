"""Behaviour of the experiment runner."""

from dataclasses import dataclass

import numpy
import pytest

from binpack.algorithms import ALGORITHMS
from binpack.algorithms.base import Algorithm
from binpack.experiments.generate import InstanceSpec, LoadProfile, generate_instance
from binpack.experiments.runner import run_experiment
from binpack.metrics import evaluate
from binpack.model import Container, Instance, Node
from binpack.shared.rng import make_rng, seed_sequence
from binpack.shared.validation import validate_solution
from binpack.solution import Assignment, Solution

SEED = 2024
RUNS = 3
SMOKE_RUNS = 2
INSTANCE = Instance(
    name="runner",
    nodes=(Node(id="n0", cpu_capacity=4.0, ram_capacity=4096.0),),
    containers=(
        Container(id="c0", cpu=1.0, ram=1024.0, priority=1),
        Container(id="c1", cpu=2.0, ram=2048.0, priority=3),
    ),
)
GENERATED_SPEC = InstanceSpec(
    containers=20,
    nodes=3,
    priority_range=(1, 5),
    load_profile=LoadProfile.MIXED,
)


@dataclass(frozen=True)
class Solve:
    """One recorded solve: the solver instance, its generator state, and its solution."""

    algorithm: Algorithm
    state: dict[str, object]
    solution: Solution


class RecordingAlgorithm(Algorithm):
    """A solver that records each solve and returns a draw-derived placement."""

    name = "recording"

    def __init__(self, name: str, instance: Instance, solves: list[Solve]) -> None:
        self.name = name
        self._instance = instance
        self._solves = solves

    def solve(self, instance: Instance, rng: numpy.random.Generator) -> Solution:
        """Record the generator state and return the draw-derived solution."""
        state = rng.bit_generator.state
        solution = _draw_solution(instance, rng)
        self._solves.append(Solve(algorithm=self, state=state, solution=solution))
        return solution


def _draw_solution(instance: Instance, rng: numpy.random.Generator) -> Solution:
    """Return a solution that launches the first container when the generator allows it."""
    if rng.random() < 0.5:
        return Solution(
            assignments=(
                Assignment(
                    node_id=instance.nodes[0].id,
                    container_ids=(instance.containers[0].id,),
                ),
            ),
            unassigned=tuple(container.id for container in instance.containers[1:]),
        )
    return Solution(
        assignments=(),
        unassigned=tuple(container.id for container in instance.containers),
    )


def _register(
    monkeypatch: pytest.MonkeyPatch, name: str, instance: Instance, solves: list[Solve]
) -> None:
    """Register a recording solver under the name in the algorithm registry."""
    monkeypatch.setitem(ALGORITHMS, name, lambda: RecordingAlgorithm(name, instance, solves))


def test_orders_results_by_requested_algorithm_then_run(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first: list[Solve] = []
    second: list[Solve] = []
    _register(monkeypatch, "recording_first", INSTANCE, first)
    _register(monkeypatch, "recording_second", INSTANCE, second)

    run = run_experiment(INSTANCE, ["recording_second", "recording_first"], RUNS, SEED)

    assert [result.algorithm for result in run.results] == ["recording_second"] * RUNS + [
        "recording_first"
    ] * RUNS
    assert run.instance == INSTANCE


def test_gives_every_algorithm_the_same_run_streams(monkeypatch: pytest.MonkeyPatch) -> None:
    first: list[Solve] = []
    second: list[Solve] = []
    _register(monkeypatch, "recording_first", INSTANCE, first)
    _register(monkeypatch, "recording_second", INSTANCE, second)
    expected = [generator.bit_generator.state for generator in seed_sequence(SEED, RUNS)]

    run_experiment(INSTANCE, ["recording_first", "recording_second"], RUNS, SEED)

    assert [solve.state for solve in first] == expected
    assert [solve.state for solve in second] == expected


def test_constructs_a_fresh_solver_for_every_solve(monkeypatch: pytest.MonkeyPatch) -> None:
    solves: list[Solve] = []
    _register(monkeypatch, "recording", INSTANCE, solves)

    run_experiment(INSTANCE, ["recording"], RUNS, SEED)

    assert len(solves) == RUNS
    assert len({id(solve.algorithm) for solve in solves}) == RUNS


def test_records_the_experiment_seed_the_solution_and_the_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    solves: list[Solve] = []
    _register(monkeypatch, "recording", INSTANCE, solves)

    run = run_experiment(INSTANCE, ["recording"], RUNS, SEED)

    assert [result.solution for result in run.results] == [solve.solution for solve in solves]
    assert all(result.seed == SEED for result in run.results)
    assert all(result.runtime_seconds >= 0.0 for result in run.results)


def test_pairs_each_result_with_its_metrics(monkeypatch: pytest.MonkeyPatch) -> None:
    solves: list[Solve] = []
    _register(monkeypatch, "recording", INSTANCE, solves)

    run = run_experiment(INSTANCE, ["recording"], RUNS, SEED)

    assert len(run.metrics) == len(run.results)
    assert run.metrics == tuple(
        evaluate(INSTANCE, result.solution, result.runtime_seconds) for result in run.results
    )


@pytest.mark.parametrize("runs", [0, -1], ids=["zero", "negative"])
def test_rejects_a_run_count_below_one(monkeypatch: pytest.MonkeyPatch, runs: int) -> None:
    solves: list[Solve] = []
    _register(monkeypatch, "recording", INSTANCE, solves)

    with pytest.raises(ValueError):
        run_experiment(INSTANCE, ["recording"], runs, SEED)

    assert solves == []


def test_rejects_a_run_count_before_resolving_the_names() -> None:
    with pytest.raises(ValueError):
        run_experiment(INSTANCE, ["unknown"], 0, SEED)


def test_rejects_an_unknown_algorithm_before_any_solve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    solves: list[Solve] = []
    _register(monkeypatch, "recording", INSTANCE, solves)

    with pytest.raises(KeyError):
        run_experiment(INSTANCE, ["recording", "unknown"], RUNS, SEED)

    assert solves == []


def test_propagates_a_stub_solver_error() -> None:
    with pytest.raises(NotImplementedError) as excinfo:
        run_experiment(INSTANCE, ["ga"], RUNS, SEED)

    assert excinfo.traceback[-1].path.name == "ga.py"


def test_runs_a_registered_algorithm_on_a_generated_instance() -> None:
    instance = generate_instance(GENERATED_SPEC, make_rng(SEED))

    run = run_experiment(instance, ["ffd"], SMOKE_RUNS, SEED)

    assert len(run.results) == len(run.metrics) == SMOKE_RUNS
    assert all(result.seed == SEED for result in run.results)
    assert all(metric.launched > 0 for metric in run.metrics)
    assert run.results[0].solution == run.results[1].solution
    for result in run.results:
        validate_solution(instance, result.solution)
