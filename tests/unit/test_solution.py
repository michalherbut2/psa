"""Behaviour of solution feasibility and utilisation."""

import pytest

from binpack.model import Container, Instance, Node
from binpack.shared.validation import InvalidSolutionError, ValidationError
from binpack.solution import (
    Assignment,
    Solution,
    Utilization,
    is_feasible,
    node_utilization,
    utilization,
)

NODE = Node(id="n0", cpu_capacity=4.0, ram_capacity=8192.0)
OTHER_NODE = Node(id="n1", cpu_capacity=8.0, ram_capacity=16384.0)
CONTAINER = Container(id="c0", cpu=1.0, ram=1024.0, priority=1)
OTHER_CONTAINER = Container(id="c1", cpu=2.0, ram=2048.0, priority=5)
INSTANCE = Instance(
    name="instance",
    nodes=(NODE, OTHER_NODE),
    containers=(CONTAINER, OTHER_CONTAINER),
)
EMPTY_INSTANCE = Instance(name="empty", nodes=(), containers=())

FEASIBLE_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1",),
)
ALL_UNASSIGNED = Solution(assignments=(), unassigned=("c0", "c1"))
EMPTY_SOLUTION = Solution(assignments=(), unassigned=())
SINGLE_ASSIGNMENT = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)

CPU_OVERLOAD_INSTANCE = Instance(
    name="cpu-overload",
    nodes=(NODE,),
    containers=(Container(id="c0", cpu=4.5, ram=1.0, priority=1),),
)
RAM_OVERLOAD_INSTANCE = Instance(
    name="ram-overload",
    nodes=(NODE,),
    containers=(Container(id="c0", cpu=1.0, ram=8193.0, priority=1),),
)

ACCEPTED_SOLUTIONS = [
    pytest.param(INSTANCE, FEASIBLE_SOLUTION, id="populated"),
    pytest.param(INSTANCE, ALL_UNASSIGNED, id="all_unassigned"),
    pytest.param(EMPTY_INSTANCE, EMPTY_SOLUTION, id="empty"),
]

REJECTED_SOLUTIONS = [
    pytest.param(
        INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n9", container_ids=("c0",)),),
            unassigned=("c1",),
        ),
        id="unknown_node",
    ),
    pytest.param(CPU_OVERLOAD_INSTANCE, SINGLE_ASSIGNMENT, id="cpu_overload"),
    pytest.param(RAM_OVERLOAD_INSTANCE, SINGLE_ASSIGNMENT, id="ram_overload"),
    pytest.param(
        INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
            unassigned=(),
        ),
        id="missing_container",
    ),
    pytest.param(
        INSTANCE,
        Solution(
            assignments=(
                Assignment(node_id="n0", container_ids=("c0",)),
                Assignment(node_id="n1", container_ids=("c0",)),
            ),
            unassigned=("c1",),
        ),
        id="duplicate_container",
    ),
]


@pytest.mark.parametrize(("instance", "solution"), ACCEPTED_SOLUTIONS)
def test_is_feasible_accepts(instance: Instance, solution: Solution) -> None:
    assert is_feasible(instance, solution) is True


@pytest.mark.parametrize(("instance", "solution"), REJECTED_SOLUTIONS)
def test_is_feasible_rejects(instance: Instance, solution: Solution) -> None:
    assert is_feasible(instance, solution) is False


def test_is_feasible_propagates_a_non_solution_error(monkeypatch: pytest.MonkeyPatch) -> None:
    error = ValidationError("boom")

    def raise_error(instance: Instance, solution: Solution) -> None:
        raise error

    monkeypatch.setattr("binpack.shared.validation.validate_solution", raise_error)

    with pytest.raises(ValidationError) as excinfo:
        is_feasible(INSTANCE, FEASIBLE_SOLUTION)

    assert excinfo.value is error


ZERO_CAPACITY_INSTANCE = Instance(
    name="zero-capacity",
    nodes=(Node(id="z", cpu_capacity=0.0, ram_capacity=0.0),),
    containers=(CONTAINER,),
)
ZERO_CAPACITY_SOLUTION = Solution(
    assignments=(Assignment(node_id="z", container_ids=("c0",)),),
    unassigned=(),
)
PARTIAL_CAPACITY_INSTANCE = Instance(
    name="partial-capacity",
    nodes=(Node(id="z", cpu_capacity=0.0, ram_capacity=8192.0),),
    containers=(CONTAINER,),
)
PARTIAL_CAPACITY_SOLUTION = Solution(
    assignments=(Assignment(node_id="z", container_ids=("c0",)),),
    unassigned=(),
)
SPLIT_SOLUTION = Solution(
    assignments=(
        Assignment(node_id="n0", container_ids=("c0",)),
        Assignment(node_id="n1", container_ids=("c1",)),
    ),
    unassigned=(),
)
COMBINED_SOLUTION = Solution(
    assignments=(Assignment(node_id="n1", container_ids=("c0", "c1")),),
    unassigned=(),
)
UNKNOWN_ASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c9")),),
    unassigned=("c1",),
)
UNKNOWN_UNASSIGNED = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1", "c9"),
)
UNKNOWN_NODE_AND_CONTAINER = Solution(
    assignments=(Assignment(node_id="n9", container_ids=("c9",)),),
    unassigned=(),
)

UTILIZATION_CASES = [
    pytest.param(INSTANCE, SPLIT_SOLUTION, Utilization(cpu=0.25, ram=0.125), id="split"),
    pytest.param(INSTANCE, ALL_UNASSIGNED, Utilization(cpu=0.0, ram=0.0), id="all_unassigned"),
    pytest.param(EMPTY_INSTANCE, EMPTY_SOLUTION, Utilization(cpu=0.0, ram=0.0), id="empty"),
    pytest.param(
        ZERO_CAPACITY_INSTANCE,
        ZERO_CAPACITY_SOLUTION,
        Utilization(cpu=0.0, ram=0.0),
        id="zero_capacity",
    ),
]

NODE_UTILIZATION_CASES = [
    pytest.param(
        INSTANCE, SPLIT_SOLUTION, "n0", Utilization(cpu=0.25, ram=0.125), id="first_node"
    ),
    pytest.param(
        INSTANCE, SPLIT_SOLUTION, "n1", Utilization(cpu=0.25, ram=0.125), id="second_node"
    ),
    pytest.param(
        INSTANCE, COMBINED_SOLUTION, "n1", Utilization(cpu=0.375, ram=0.1875), id="combined"
    ),
    pytest.param(
        INSTANCE, FEASIBLE_SOLUTION, "n1", Utilization(cpu=0.0, ram=0.0), id="no_assignment"
    ),
    pytest.param(
        INSTANCE, ALL_UNASSIGNED, "n0", Utilization(cpu=0.0, ram=0.0), id="all_unassigned"
    ),
    pytest.param(
        ZERO_CAPACITY_INSTANCE,
        ZERO_CAPACITY_SOLUTION,
        "z",
        Utilization(cpu=0.0, ram=0.0),
        id="zero_capacity",
    ),
    pytest.param(
        PARTIAL_CAPACITY_INSTANCE,
        PARTIAL_CAPACITY_SOLUTION,
        "z",
        Utilization(cpu=0.0, ram=0.125),
        id="one_zero_capacity",
    ),
]


@pytest.mark.parametrize(("instance", "solution", "expected"), UTILIZATION_CASES)
def test_utilization_returns_fractions(
    instance: Instance, solution: Solution, expected: Utilization
) -> None:
    assert utilization(instance, solution) == expected


@pytest.mark.parametrize(
    ("instance", "solution"),
    [
        pytest.param(INSTANCE, UNKNOWN_ASSIGNED, id="assigned"),
        pytest.param(INSTANCE, UNKNOWN_UNASSIGNED, id="unassigned"),
    ],
)
def test_utilization_rejects_an_unknown_container(instance: Instance, solution: Solution) -> None:
    with pytest.raises(InvalidSolutionError, match="unknown to the instance"):
        utilization(instance, solution)


@pytest.mark.parametrize(("instance", "solution", "node_id", "expected"), NODE_UTILIZATION_CASES)
def test_node_utilization_returns_fractions(
    instance: Instance, solution: Solution, node_id: str, expected: Utilization
) -> None:
    assert node_utilization(instance, solution, node_id) == expected


def test_node_utilization_rejects_an_unknown_node() -> None:
    with pytest.raises(KeyError):
        node_utilization(INSTANCE, SPLIT_SOLUTION, "n9")


@pytest.mark.parametrize(
    ("solution", "node_id"),
    [
        pytest.param(UNKNOWN_ASSIGNED, "n0", id="assigned"),
        pytest.param(UNKNOWN_UNASSIGNED, "n0", id="unassigned"),
    ],
)
def test_node_utilization_rejects_an_unknown_container(solution: Solution, node_id: str) -> None:
    with pytest.raises(InvalidSolutionError, match="unknown to the instance"):
        node_utilization(INSTANCE, solution, node_id)


def test_node_utilization_checks_the_node_before_the_containers() -> None:
    with pytest.raises(KeyError):
        node_utilization(INSTANCE, UNKNOWN_NODE_AND_CONTAINER, "n9")
