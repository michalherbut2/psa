"""Behaviour of the First Fit Decreasing baseline."""

from dataclasses import replace

import pytest

from binpack.algorithms.ffd import FirstFitDecreasing
from binpack.experiments.generate import InstanceSpec, LoadProfile, generate_instance
from binpack.model import Container, Instance, Node
from binpack.shared.rng import make_rng
from binpack.shared.validation import validate_solution
from binpack.solution import Assignment, Solution

SEED = 1234

ORDER_NODES = (
    Node(id="n0", cpu_capacity=2.0, ram_capacity=2000.0),
    Node(id="n1", cpu_capacity=5.0, ram_capacity=5000.0),
)
ORDER_C0 = Container(id="c0", cpu=1.0, ram=2500.0, priority=5)
ORDER_C2 = Container(id="c2", cpu=5.0, ram=1000.0, priority=1)
ORDER_INSTANCE = Instance(name="order", nodes=ORDER_NODES, containers=(ORDER_C0, ORDER_C2))
ORDER_SOLUTION = Solution(
    assignments=(Assignment(node_id="n1", container_ids=("c2",)),),
    unassigned=("c0",),
)
REVERSED_PRIORITY_INSTANCE = replace(
    ORDER_INSTANCE,
    containers=(replace(ORDER_C0, priority=1), replace(ORDER_C2, priority=5)),
)
C0_ON_N1 = Solution(
    assignments=(Assignment(node_id="n1", container_ids=("c0",)),),
    unassigned=(),
)

TIE_INSTANCE = Instance(
    name="tie",
    nodes=(Node(id="n0", cpu_capacity=2.0, ram_capacity=2000.0),),
    containers=(
        Container(id="c1", cpu=1.5, ram=250.0, priority=1),
        Container(id="c0", cpu=1.0, ram=1500.0, priority=1),
    ),
)
TIE_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=("c1",),
)

FIRST_FIT_INSTANCE = Instance(
    name="first_fit",
    nodes=(
        Node(id="n0", cpu_capacity=4.0, ram_capacity=4000.0),
        Node(id="n1", cpu_capacity=4.0, ram_capacity=4000.0),
    ),
    containers=(Container(id="c0", cpu=1.0, ram=1000.0, priority=1),),
)
FIRST_FIT_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c0",)),),
    unassigned=(),
)

CPU_BLOCK_INSTANCE = Instance(
    name="cpu_block",
    nodes=(
        Node(id="n0", cpu_capacity=2.0, ram_capacity=4000.0),
        Node(id="n1", cpu_capacity=8.0, ram_capacity=8000.0),
    ),
    containers=(Container(id="c0", cpu=3.0, ram=1000.0, priority=1),),
)

RAM_BLOCK_INSTANCE = Instance(
    name="ram_block",
    nodes=(
        Node(id="n0", cpu_capacity=8.0, ram_capacity=1000.0),
        Node(id="n1", cpu_capacity=8.0, ram_capacity=8000.0),
    ),
    containers=(Container(id="c0", cpu=1.0, ram=2000.0, priority=1),),
)

INSTANCE_ORDER_INSTANCE = Instance(
    name="instance_order",
    nodes=(
        Node(id="n1", cpu_capacity=8.0, ram_capacity=8000.0),
        Node(id="n0", cpu_capacity=4.0, ram_capacity=4000.0),
    ),
    containers=(Container(id="c0", cpu=1.0, ram=1000.0, priority=1),),
)

CANONICAL_INSTANCE = Instance(
    name="canonical",
    nodes=(Node(id="n0", cpu_capacity=4.0, ram_capacity=4000.0),),
    containers=(
        Container(id="c3", cpu=3.0, ram=3000.0, priority=1),
        Container(id="c5", cpu=2.0, ram=500.0, priority=1),
        Container(id="c4", cpu=2.0, ram=400.0, priority=1),
        Container(id="c1", cpu=1.0, ram=1000.0, priority=1),
        Container(id="c0", cpu=0.5, ram=100.0, priority=1),
    ),
)
CANONICAL_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c1", "c3")),),
    unassigned=("c0", "c4", "c5"),
)

UNFITTABLE_INSTANCE = Instance(
    name="unfittable",
    nodes=(Node(id="n0", cpu_capacity=1.0, ram_capacity=1000.0),),
    containers=(Container(id="c0", cpu=2.0, ram=500.0, priority=1),),
)
UNFITTABLE_SOLUTION = Solution(assignments=(), unassigned=("c0",))

NUMERIC_TIE_INSTANCE = Instance(
    name="numeric_tie",
    nodes=(Node(id="n0", cpu_capacity=1.0, ram_capacity=1000.0),),
    containers=(
        Container(id="c10", cpu=1.0, ram=1000.0, priority=1),
        Container(id="c2", cpu=1.0, ram=1000.0, priority=1),
    ),
)
NUMERIC_TIE_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c2",)),),
    unassigned=("c10",),
)

NUMERIC_ASSIGNMENT_INSTANCE = Instance(
    name="numeric_assignment",
    nodes=(Node(id="n0", cpu_capacity=2.0, ram_capacity=2000.0),),
    containers=(
        Container(id="c10", cpu=1.0, ram=1000.0, priority=1),
        Container(id="c2", cpu=1.0, ram=1000.0, priority=1),
    ),
)
NUMERIC_ASSIGNMENT_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c2", "c10")),),
    unassigned=(),
)

NUMERIC_UNASSIGNED_INSTANCE = Instance(
    name="numeric_unassigned",
    nodes=(Node(id="n0", cpu_capacity=1.0, ram_capacity=1000.0),),
    containers=(
        Container(id="c10", cpu=1.0, ram=1000.0, priority=1),
        Container(id="c2", cpu=1.0, ram=1000.0, priority=1),
        Container(id="c1", cpu=1.0, ram=1000.0, priority=1),
    ),
)
NUMERIC_UNASSIGNED_SOLUTION = Solution(
    assignments=(Assignment(node_id="n0", container_ids=("c1",)),),
    unassigned=("c2", "c10"),
)

EMPTY_CONTAINERS_INSTANCE = Instance(
    name="empty",
    nodes=(Node(id="n0", cpu_capacity=4.0, ram_capacity=4000.0),),
    containers=(),
)
NO_NODES_INSTANCE = Instance(
    name="no_nodes",
    nodes=(),
    containers=(
        Container(id="c2", cpu=1.0, ram=1.0, priority=1),
        Container(id="c0", cpu=1.0, ram=1.0, priority=1),
        Container(id="c1", cpu=1.0, ram=1.0, priority=1),
    ),
)

PLACEMENT_CASES = [
    pytest.param(ORDER_INSTANCE, ORDER_SOLUTION, id="dominant_order"),
    pytest.param(TIE_INSTANCE, TIE_SOLUTION, id="identifier_tie_break"),
    pytest.param(FIRST_FIT_INSTANCE, FIRST_FIT_SOLUTION, id="first_node_wins"),
    pytest.param(CPU_BLOCK_INSTANCE, C0_ON_N1, id="cpu_blocks_first_node"),
    pytest.param(RAM_BLOCK_INSTANCE, C0_ON_N1, id="ram_blocks_first_node"),
    pytest.param(
        INSTANCE_ORDER_INSTANCE,
        C0_ON_N1,
        id="instance_order_not_id_order",
    ),
    pytest.param(CANONICAL_INSTANCE, CANONICAL_SOLUTION, id="canonical_output"),
    pytest.param(UNFITTABLE_INSTANCE, UNFITTABLE_SOLUTION, id="unfittable_container"),
    pytest.param(NUMERIC_TIE_INSTANCE, NUMERIC_TIE_SOLUTION, id="numeric_tie_break"),
    pytest.param(
        NUMERIC_ASSIGNMENT_INSTANCE,
        NUMERIC_ASSIGNMENT_SOLUTION,
        id="numeric_assignment_order",
    ),
    pytest.param(
        NUMERIC_UNASSIGNED_INSTANCE,
        NUMERIC_UNASSIGNED_SOLUTION,
        id="numeric_unassigned_order",
    ),
]

PRIORITY_CASES = [
    pytest.param(ORDER_INSTANCE, id="priority_agrees_with_dominant_order"),
    pytest.param(REVERSED_PRIORITY_INSTANCE, id="priority_opposes_dominant_order"),
]

DEGENERATE_CASES = [
    pytest.param(
        EMPTY_CONTAINERS_INSTANCE,
        Solution(assignments=(), unassigned=()),
        id="empty_containers",
    ),
    pytest.param(
        NO_NODES_INSTANCE,
        Solution(assignments=(), unassigned=("c0", "c1", "c2")),
        id="no_nodes",
    ),
]

BASE_GENERATED_SPEC = InstanceSpec(
    containers=200,
    nodes=3,
    priority_range=(1, 5),
    load_profile=LoadProfile.MIXED,
)

GENERATED_CASES = [
    pytest.param(replace(BASE_GENERATED_SPEC, load_profile=profile), id=profile.name.lower())
    for profile in LoadProfile
] + [
    pytest.param(replace(BASE_GENERATED_SPEC, containers=500, nodes=5), id="wide_mixed"),
    pytest.param(replace(BASE_GENERATED_SPEC, containers=1, nodes=1), id="single_container"),
]


@pytest.mark.parametrize(("instance", "expected"), PLACEMENT_CASES)
def test_first_fit_decreasing_places_the_hand_computed_solution(
    instance: Instance, expected: Solution
) -> None:
    assert FirstFitDecreasing().solve(instance, make_rng(SEED)) == expected


@pytest.mark.parametrize("instance", PRIORITY_CASES)
def test_priority_never_orders_the_placement(instance: Instance) -> None:
    assert FirstFitDecreasing().solve(instance, make_rng(SEED)) == ORDER_SOLUTION


@pytest.mark.parametrize(("instance", "expected"), DEGENERATE_CASES)
def test_returns_no_assignments_for_an_empty_or_nodeless_instance(
    instance: Instance, expected: Solution
) -> None:
    assert FirstFitDecreasing().solve(instance, make_rng(SEED)) == expected


def test_is_identical_across_generator_states() -> None:
    algorithm = FirstFitDecreasing()

    assert algorithm.solve(ORDER_INSTANCE, make_rng(1)) == algorithm.solve(
        ORDER_INSTANCE, make_rng(2)
    )


@pytest.mark.parametrize("spec", GENERATED_CASES)
def test_output_passes_validation_on_generated_instances(spec: InstanceSpec) -> None:
    instance = generate_instance(spec, make_rng(SEED))

    validate_solution(instance, FirstFitDecreasing().solve(instance, make_rng(SEED)))
