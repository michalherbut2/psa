"""Behaviour of the objective value, count weight, and cost."""

import pytest

from binpack.model import Container, Instance, Node
from binpack.objective import cost, count_weight, objective_value
from binpack.shared.validation import InvalidSolutionError
from binpack.solution import Assignment, Solution

NODE = Node(id="n0", cpu_capacity=4.0, ram_capacity=8192.0)
CONTAINER = Container(id="c0", cpu=1.0, ram=1024.0, priority=1)
OTHER_CONTAINER = Container(id="c1", cpu=2.0, ram=2048.0, priority=5)
THIRD_CONTAINER = Container(id="c2", cpu=1.0, ram=1024.0, priority=3)
INSTANCE = Instance(
    name="instance",
    nodes=(NODE,),
    containers=(CONTAINER, OTHER_CONTAINER, THIRD_CONTAINER),
)
EMPTY_INSTANCE = Instance(name="empty", nodes=(), containers=())
OVERLOAD_INSTANCE = Instance(
    name="overload",
    nodes=(Node(id="n0", cpu_capacity=1.0, ram_capacity=1.0),),
    containers=(Container(id="c0", cpu=100.0, ram=100.0, priority=2),),
)

ALL_LAUNCHED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c1", "c2")),),
    unassigned=(),
)
TWO_LAUNCHED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c1")),),
    unassigned=("c2",),
)
ONE_LAUNCHED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1", "c2"),
)
NONE_LAUNCHED = Solution(assignments=(), unassigned=("c0", "c1", "c2"))
EMPTY_SOLUTION = Solution(assignments=(), unassigned=())
OVERLOAD_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)
DUPLICATE_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c0")),),
    unassigned=(),
)
UNKNOWN_ASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c9")),),
    unassigned=("c1", "c2"),
)
UNKNOWN_UNASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1", "c2", "c9"),
)
UNKNOWN_ASSIGNMENT_IDS = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c9",)),),
    unassigned=("c0", "c1", "c2"),
)

COUNT_WEIGHT_CASES = [
    pytest.param(INSTANCE, 16.0, id="three_containers"),
    pytest.param(EMPTY_INSTANCE, 1.0, id="no_containers"),
]

OBJECTIVE_VALUE_CASES = [
    pytest.param(INSTANCE, ALL_LAUNCHED, 57.0, id="all_launched"),
    pytest.param(INSTANCE, ONE_LAUNCHED, 17.0, id="one_launched"),
    pytest.param(INSTANCE, NONE_LAUNCHED, 0.0, id="none_launched"),
    pytest.param(EMPTY_INSTANCE, EMPTY_SOLUTION, 0.0, id="empty"),
    pytest.param(OVERLOAD_INSTANCE, OVERLOAD_SOLUTION, 8.0, id="capacity_ignored"),
    pytest.param(INSTANCE, DUPLICATE_SOLUTION, 34.0, id="duplicate_ignored"),
]

COST_CASES = [
    pytest.param(INSTANCE, ALL_LAUNCHED, 0, id="none_costly"),
    pytest.param(INSTANCE, TWO_LAUNCHED, 1, id="one_costly"),
    pytest.param(INSTANCE, ONE_LAUNCHED, 2, id="two_costly"),
    pytest.param(INSTANCE, NONE_LAUNCHED, 3, id="all_costly"),
    pytest.param(EMPTY_INSTANCE, EMPTY_SOLUTION, 0, id="empty"),
    pytest.param(INSTANCE, UNKNOWN_ASSIGNMENT_IDS, 3, id="unknown_ignored"),
]


@pytest.mark.parametrize(("instance", "expected"), COUNT_WEIGHT_CASES)
def test_count_weight_returns_the_weighted_count(instance: Instance, expected: float) -> None:
    assert count_weight(instance) == expected


@pytest.mark.parametrize(("instance", "solution", "expected"), OBJECTIVE_VALUE_CASES)
def test_objective_value_sums_the_weighted_priorities(
    instance: Instance, solution: Solution, expected: float
) -> None:
    assert objective_value(instance, solution) == expected


@pytest.mark.parametrize(
    "solution",
    [
        pytest.param(UNKNOWN_ASSIGNED, id="assigned"),
        pytest.param(UNKNOWN_UNASSIGNED, id="unassigned"),
    ],
)
def test_objective_value_rejects_an_unknown_container(solution: Solution) -> None:
    with pytest.raises(InvalidSolutionError, match="unknown to the instance"):
        objective_value(INSTANCE, solution)


@pytest.mark.parametrize(("instance", "solution", "expected"), COST_CASES)
def test_cost_counts_the_unlaunched_containers(
    instance: Instance, solution: Solution, expected: int
) -> None:
    assert cost(instance, solution) == expected
