"""Behaviour of the quality metrics and the stability aggregation."""

import pytest

from binpack.metrics import aggregate, evaluate
from binpack.model import Container, Instance, Node
from binpack.results import QualityMetrics, StabilityReport
from binpack.shared.validation import InvalidSolutionError
from binpack.solution import Assignment, Solution

NODE = Node(id="n0", cpu_capacity=4.0, ram_capacity=8192.0)
OTHER_NODE = Node(id="n1", cpu_capacity=8.0, ram_capacity=16384.0)
CONTAINER = Container(id="c0", cpu=1.0, ram=1024.0, priority=1)
OTHER_CONTAINER = Container(id="c1", cpu=2.0, ram=2048.0, priority=5)
THIRD_CONTAINER = Container(id="c2", cpu=1.0, ram=1024.0, priority=3)
FOURTH_CONTAINER = Container(id="c3", cpu=1.0, ram=1024.0, priority=2)
INSTANCE = Instance(
    name="instance",
    nodes=(NODE, OTHER_NODE),
    containers=(CONTAINER, OTHER_CONTAINER, THIRD_CONTAINER, FOURTH_CONTAINER),
)
SINGLE_INSTANCE = Instance(name="single", nodes=(NODE,), containers=(CONTAINER,))
EMPTY_INSTANCE = Instance(name="empty", nodes=(), containers=())
OVERLOAD_INSTANCE = Instance(
    name="overload",
    nodes=(Node(id="n0", cpu_capacity=1.0, ram_capacity=1.0),),
    containers=(Container(id="c0", cpu=100.0, ram=100.0, priority=2),),
)

HALF_LAUNCHED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c1")),),
    unassigned=("c2", "c3"),
)
SINGLE_LAUNCHED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)
ALL_UNASSIGNED = Solution(assignments=(), unassigned=("c0", "c1", "c2", "c3"))
EMPTY_SOLUTION = Solution(assignments=(), unassigned=())
OVERLOAD_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)
UNKNOWN_ASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c9")),),
    unassigned=("c1",),
)
UNKNOWN_UNASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1", "c2", "c3", "c9"),
)

EVALUATE_CASES = [
    pytest.param(
        INSTANCE,
        HALF_LAUNCHED,
        0.5,
        QualityMetrics(
            launched=2,
            priority_sum=6,
            served_fraction=0.5,
            cpu_utilization=0.25,
            ram_utilization=0.125,
            objective_value=48.0,
            runtime_seconds=0.5,
        ),
        id="half_launched",
    ),
    pytest.param(
        SINGLE_INSTANCE,
        SINGLE_LAUNCHED,
        2.0,
        QualityMetrics(
            launched=1,
            priority_sum=1,
            served_fraction=1.0,
            cpu_utilization=0.25,
            ram_utilization=0.125,
            objective_value=7.0,
            runtime_seconds=2.0,
        ),
        id="single",
    ),
    pytest.param(
        INSTANCE,
        ALL_UNASSIGNED,
        1.5,
        QualityMetrics(
            launched=0,
            priority_sum=0,
            served_fraction=0.0,
            cpu_utilization=0.0,
            ram_utilization=0.0,
            objective_value=0.0,
            runtime_seconds=1.5,
        ),
        id="all_unassigned",
    ),
    pytest.param(
        EMPTY_INSTANCE,
        EMPTY_SOLUTION,
        0.0,
        QualityMetrics(
            launched=0,
            priority_sum=0,
            served_fraction=0.0,
            cpu_utilization=0.0,
            ram_utilization=0.0,
            objective_value=0.0,
            runtime_seconds=0.0,
        ),
        id="empty",
    ),
]


def run_metrics(launched: int, objective: float) -> QualityMetrics:
    """Return a metric record carrying only the fields aggregation reads."""
    return QualityMetrics(
        launched=launched,
        priority_sum=0,
        served_fraction=0.0,
        cpu_utilization=0.0,
        ram_utilization=0.0,
        objective_value=objective,
        runtime_seconds=0.0,
    )


AGGREGATE_CASES = [
    pytest.param(
        (run_metrics(1, 10.0), run_metrics(3, 20.0)),
        StabilityReport(
            runs=2,
            launched_mean=2.0,
            launched_std=1.0,
            objective_mean=15.0,
            objective_std=5.0,
        ),
        id="two_runs",
    ),
    pytest.param(
        (run_metrics(2, 7.0),),
        StabilityReport(
            runs=1,
            launched_mean=2.0,
            launched_std=0.0,
            objective_mean=7.0,
            objective_std=0.0,
        ),
        id="single_run",
    ),
    pytest.param(
        (run_metrics(2, 5.0), run_metrics(2, 5.0), run_metrics(2, 5.0)),
        StabilityReport(
            runs=3,
            launched_mean=2.0,
            launched_std=0.0,
            objective_mean=5.0,
            objective_std=0.0,
        ),
        id="identical_runs",
    ),
]


@pytest.mark.parametrize(("instance", "solution", "runtime", "expected"), EVALUATE_CASES)
def test_evaluate_derives_the_quality_metrics(
    instance: Instance, solution: Solution, runtime: float, expected: QualityMetrics
) -> None:
    assert evaluate(instance, solution, runtime) == expected


def test_evaluate_does_not_validate_the_solution() -> None:
    metrics = evaluate(OVERLOAD_INSTANCE, OVERLOAD_SOLUTION, 0.25)

    assert metrics == QualityMetrics(
        launched=1,
        priority_sum=2,
        served_fraction=1.0,
        cpu_utilization=100.0,
        ram_utilization=100.0,
        objective_value=8.0,
        runtime_seconds=0.25,
    )


@pytest.mark.parametrize(
    "solution",
    [
        pytest.param(UNKNOWN_ASSIGNED, id="assigned"),
        pytest.param(UNKNOWN_UNASSIGNED, id="unassigned"),
    ],
)
def test_evaluate_propagates_an_unknown_container(solution: Solution) -> None:
    with pytest.raises(InvalidSolutionError, match="unknown to the instance"):
        evaluate(INSTANCE, solution, 0.0)


@pytest.mark.parametrize(("runs", "expected"), AGGREGATE_CASES)
def test_aggregate_returns_the_stability_report(
    runs: tuple[QualityMetrics, ...], expected: StabilityReport
) -> None:
    assert aggregate(runs) == expected


def test_aggregate_rejects_an_empty_sequence() -> None:
    with pytest.raises(ValueError):
        aggregate(())
