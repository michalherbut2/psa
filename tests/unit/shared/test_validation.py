"""Exception hierarchy and invariants of the validation helper."""

from dataclasses import replace

import pytest

from binpack.model import Container, Instance, Node
from binpack.shared.validation import (
    InvalidInstanceError,
    InvalidSolutionError,
    ValidationError,
    validate_instance,
    validate_solution,
)
from binpack.solution import Assignment, Solution

NODE = Node(id="n0", cpu_capacity=4.0, ram_capacity=8192.0)
OTHER_NODE = Node(id="n1", cpu_capacity=8.0, ram_capacity=16384.0)
CONTAINER = Container(id="c0", cpu=1.0, ram=1024.0, priority=1)
OTHER_CONTAINER = Container(id="c1", cpu=2.0, ram=2048.0, priority=5)
VALID_INSTANCE = Instance(
    name="valid",
    nodes=(NODE, OTHER_NODE),
    containers=(CONTAINER, OTHER_CONTAINER),
)
EMPTY_INSTANCE = Instance(name="empty", nodes=(), containers=())


VALID_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1",),
)
ALL_UNASSIGNED = Solution(assignments=(), unassigned=("c0", "c1"))
EMPTY_SOLUTION = Solution(assignments=(), unassigned=())
EMPTY_ASSIGNMENT = Solution(
    assignments=(Assignment(node_id="n0", container_ids=()),),
    unassigned=("c0", "c1"),
)
EXACT_INSTANCE = Instance(
    name="exact",
    nodes=(Node(id="n0", cpu_capacity=3.0, ram_capacity=3072.0),),
    containers=(CONTAINER, OTHER_CONTAINER),
)
EXACT_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c1")),),
    unassigned=(),
)
FLOAT_CPU_CONTAINER = Container(id="c0", cpu=0.1, ram=0.25, priority=1)
FLOAT_RAM_CONTAINER = Container(id="c1", cpu=0.2, ram=0.25, priority=2)
FLOAT_INSTANCE = Instance(
    name="float",
    nodes=(Node(id="n0", cpu_capacity=0.1 + 0.2, ram_capacity=0.5),),
    containers=(FLOAT_CPU_CONTAINER, FLOAT_RAM_CONTAINER),
)
FLOAT_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0", "c1")),),
    unassigned=(),
)
TOLERANCE_INSTANCE = Instance(
    name="tolerance",
    nodes=(Node(id="n0", cpu_capacity=0.3, ram_capacity=0.5),),
    containers=(FLOAT_CPU_CONTAINER, FLOAT_RAM_CONTAINER),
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
SINGLE_ASSIGNMENT = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)

ACCEPTED_INSTANCES = [
    pytest.param(VALID_INSTANCE, id="populated"),
    pytest.param(EMPTY_INSTANCE, id="empty"),
]

REJECTED_INSTANCES = [
    pytest.param(
        replace(VALID_INSTANCE, nodes=(NODE, replace(NODE, cpu_capacity=8.0))),
        "node identifiers must be unique",
        id="duplicate_node_id",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(CONTAINER, replace(CONTAINER, cpu=2.0))),
        "container identifiers must be unique",
        id="duplicate_container_id",
    ),
    pytest.param(
        replace(VALID_INSTANCE, nodes=(replace(NODE, cpu_capacity=0.0),)),
        "strictly positive capacities",
        id="zero_node_cpu",
    ),
    pytest.param(
        replace(VALID_INSTANCE, nodes=(replace(NODE, cpu_capacity=-1.0),)),
        "strictly positive capacities",
        id="negative_node_cpu",
    ),
    pytest.param(
        replace(VALID_INSTANCE, nodes=(replace(NODE, ram_capacity=0.0),)),
        "strictly positive capacities",
        id="zero_node_ram",
    ),
    pytest.param(
        replace(VALID_INSTANCE, nodes=(replace(NODE, ram_capacity=-1.0),)),
        "strictly positive capacities",
        id="negative_node_ram",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, cpu=0.0),)),
        "strictly positive demands",
        id="zero_container_cpu",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, cpu=-1.0),)),
        "strictly positive demands",
        id="negative_container_cpu",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, ram=0.0),)),
        "strictly positive demands",
        id="zero_container_ram",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, ram=-1.0),)),
        "strictly positive demands",
        id="negative_container_ram",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, priority=0),)),
        "integer on the 1-5 scale",
        id="zero_priority",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, priority=6),)),
        "integer on the 1-5 scale",
        id="high_priority",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, priority=2.5),)),
        "integer on the 1-5 scale",
        id="fractional_priority",
    ),
    pytest.param(
        replace(VALID_INSTANCE, containers=(replace(CONTAINER, priority="3"),)),
        "integer on the 1-5 scale",
        id="text_priority",
    ),
]

ACCEPTED_SOLUTIONS = [
    pytest.param(VALID_INSTANCE, VALID_SOLUTION, id="populated"),
    pytest.param(VALID_INSTANCE, ALL_UNASSIGNED, id="all_unassigned"),
    pytest.param(EMPTY_INSTANCE, EMPTY_SOLUTION, id="empty"),
    pytest.param(EXACT_INSTANCE, EXACT_SOLUTION, id="exact_capacity"),
    pytest.param(VALID_INSTANCE, EMPTY_ASSIGNMENT, id="empty_assignment"),
    pytest.param(FLOAT_INSTANCE, FLOAT_SOLUTION, id="exact_float"),
]

REJECTED_SOLUTIONS = [
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n9", container_ids=("c0",)),),
            unassigned=("c1",),
        ),
        "node 'n9' is unknown to the instance",
        id="unknown_node",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(
                Assignment(node_id="n0", container_ids=("c0",)),
                Assignment(node_id="n0", container_ids=("c1",)),
            ),
            unassigned=(),
        ),
        "appears in more than one assignment",
        id="duplicate_node",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0", "c9")),),
            unassigned=("c1",),
        ),
        "container 'c9' is unknown to the instance",
        id="unknown_assigned_container",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
            unassigned=("c1", "c9"),
        ),
        "container 'c9' is unknown to the instance",
        id="unknown_unassigned_container",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
            unassigned=(),
        ),
        "exactly once across assignments and unassigned",
        id="missing_container",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(
                Assignment(node_id="n0", container_ids=("c0",)),
                Assignment(node_id="n1", container_ids=("c0",)),
            ),
            unassigned=("c1",),
        ),
        "exactly once across assignments and unassigned",
        id="duplicate_container_across_nodes",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
            unassigned=("c0", "c1"),
        ),
        "exactly once across assignments and unassigned",
        id="assigned_and_unassigned",
    ),
    pytest.param(
        VALID_INSTANCE,
        Solution(
            assignments=(Assignment(node_id="n0", container_ids=("c0", "c0")),),
            unassigned=("c1",),
        ),
        "exactly once across assignments and unassigned",
        id="duplicate_container_within_assignment",
    ),
    pytest.param(
        CPU_OVERLOAD_INSTANCE,
        SINGLE_ASSIGNMENT,
        "CPU demand exceeds its capacity",
        id="cpu_overload",
    ),
    pytest.param(
        RAM_OVERLOAD_INSTANCE,
        SINGLE_ASSIGNMENT,
        "RAM demand exceeds its capacity",
        id="ram_overload",
    ),
    pytest.param(
        TOLERANCE_INSTANCE,
        FLOAT_SOLUTION,
        "CPU demand exceeds its capacity",
        id="exact_capacity_rejects_without_tolerance",
    ),
]


@pytest.mark.parametrize(
    ("error", "base"),
    [
        (InvalidInstanceError, ValidationError),
        (InvalidSolutionError, ValidationError),
        (ValidationError, Exception),
    ],
    ids=["invalid_instance", "invalid_solution", "validation"],
)
def test_exception_hierarchy(error: type[Exception], base: type[Exception]) -> None:
    assert issubclass(error, base)


@pytest.mark.parametrize("instance", ACCEPTED_INSTANCES)
def test_validate_instance_accepts(instance: Instance) -> None:
    assert validate_instance(instance) is None


@pytest.mark.parametrize(("instance", "rule"), REJECTED_INSTANCES)
def test_validate_instance_rejects(instance: Instance, rule: str) -> None:
    with pytest.raises(InvalidInstanceError, match=rule):
        validate_instance(instance)


@pytest.mark.parametrize(("instance", "solution"), ACCEPTED_SOLUTIONS)
def test_validate_solution_accepts(instance: Instance, solution: Solution) -> None:
    assert validate_solution(instance, solution) is None


@pytest.mark.parametrize(("instance", "solution", "rule"), REJECTED_SOLUTIONS)
def test_validate_solution_rejects(instance: Instance, solution: Solution, rule: str) -> None:
    with pytest.raises(InvalidSolutionError, match=rule):
        validate_solution(instance, solution)
