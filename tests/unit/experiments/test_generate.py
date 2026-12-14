"""Behaviour of the instance generator and its declared types."""

import math
import statistics
from collections.abc import Sequence
from dataclasses import replace

import pytest

from binpack.constants import PRIORITY_MAX, PRIORITY_MIN
from binpack.experiments.generate import (
    InstanceSpec,
    LoadProfile,
    generate_instance,
)
from binpack.model import Instance
from binpack.shared.rng import make_rng
from binpack.shared.validation import validate_instance

SEED = 1234
NODES = 3
CONTAINERS = 200
PRIORITY_RANGE = (1, 5)
CPU_CAPACITY_RANGE = (4.0, 16.0)
RAM_CAPACITY_RANGE = (8192.0, 32768.0)
OVERSUBSCRIPTION = 1.4
MIXED_DISPERSION_TOLERANCE = 0.1

PROFILES = list(LoadProfile)

VALID_SPEC = InstanceSpec(
    containers=CONTAINERS,
    nodes=NODES,
    priority_range=PRIORITY_RANGE,
    load_profile=LoadProfile.MIXED,
)

INVALID_SPECS = [
    pytest.param(replace(VALID_SPEC, nodes=0), id="zero_nodes"),
    pytest.param(replace(VALID_SPEC, nodes=-1), id="negative_nodes"),
    pytest.param(replace(VALID_SPEC, containers=0), id="zero_containers"),
    pytest.param(replace(VALID_SPEC, containers=-1), id="negative_containers"),
    pytest.param(
        replace(VALID_SPEC, priority_range=(PRIORITY_MIN - 1, PRIORITY_MAX)),
        id="low_bound_below_scale",
    ),
    pytest.param(
        replace(VALID_SPEC, priority_range=(PRIORITY_MIN, PRIORITY_MAX + 1)),
        id="high_bound_above_scale",
    ),
    pytest.param(
        replace(VALID_SPEC, priority_range=(PRIORITY_MIN - 1, PRIORITY_MAX + 1)),
        id="both_bounds_outside_scale",
    ),
    pytest.param(
        replace(VALID_SPEC, priority_range=(PRIORITY_MAX, PRIORITY_MIN)),
        id="inverted_range",
    ),
]

PRIORITY_RANGES = [
    pytest.param((PRIORITY_MIN, PRIORITY_MAX), id="full_scale"),
    pytest.param((PRIORITY_MIN + 1, PRIORITY_MAX - 1), id="inner_band"),
    pytest.param((PRIORITY_MAX, PRIORITY_MAX), id="top_point"),
    pytest.param((PRIORITY_MIN, PRIORITY_MIN), id="bottom_point"),
]

VALIDATION_CASES = [
    pytest.param(1, 1, LoadProfile.MIXED, id="single_node_single_container"),
    pytest.param(NODES, CONTAINERS, LoadProfile.CPU_HEAVY, id="cpu_heavy"),
    pytest.param(NODES, CONTAINERS, LoadProfile.RAM_HEAVY, id="ram_heavy"),
    pytest.param(5, 500, LoadProfile.MIXED, id="wide_mixed"),
]


def _profiled_instance(profile: LoadProfile) -> Instance:
    """Return the valid spec's instance under the load profile."""
    return generate_instance(replace(VALID_SPEC, load_profile=profile), make_rng(SEED))


def _coefficient_of_variation(values: Sequence[float]) -> float:
    """Return the population standard deviation relative to the mean."""
    return statistics.pstdev(values) / statistics.fmean(values)


def _demand_dispersions(instance: Instance) -> tuple[float, float]:
    """Return the CPU and RAM coefficient of variation of the demands."""
    return (
        _coefficient_of_variation([container.cpu for container in instance.containers]),
        _coefficient_of_variation([container.ram for container in instance.containers]),
    )


def test_declares_every_load_profile() -> None:
    assert {profile.name for profile in LoadProfile} == {"CPU_HEAVY", "RAM_HEAVY", "MIXED"}


@pytest.mark.parametrize("spec", INVALID_SPECS)
def test_generate_instance_rejects_an_invalid_spec(spec: InstanceSpec) -> None:
    with pytest.raises(ValueError):
        generate_instance(spec, make_rng(SEED))


def test_generate_instance_returns_the_requested_counts_and_identifiers() -> None:
    instance = generate_instance(VALID_SPEC, make_rng(SEED))

    assert [node.id for node in instance.nodes] == [f"n{index}" for index in range(NODES)]
    assert [container.id for container in instance.containers] == [
        f"c{index}" for index in range(CONTAINERS)
    ]


@pytest.mark.parametrize("profile", PROFILES)
def test_generate_instance_names_the_instance_after_the_spec(profile: LoadProfile) -> None:
    instance = _profiled_instance(profile)

    assert instance.name == f"generated-{NODES}n-{CONTAINERS}c-{profile.name}"


@pytest.mark.parametrize("priority_range", PRIORITY_RANGES)
def test_generate_instance_draws_priorities_inside_the_range(
    priority_range: tuple[int, int],
) -> None:
    instance = generate_instance(
        replace(VALID_SPEC, priority_range=priority_range), make_rng(SEED)
    )

    low, high = priority_range
    assert all(low <= container.priority <= high for container in instance.containers)


def test_generate_instance_draws_capacities_inside_the_declared_ranges() -> None:
    instance = generate_instance(VALID_SPEC, make_rng(SEED))

    assert all(
        CPU_CAPACITY_RANGE[0] <= node.cpu_capacity <= CPU_CAPACITY_RANGE[1]
        for node in instance.nodes
    )
    assert all(
        RAM_CAPACITY_RANGE[0] <= node.ram_capacity <= RAM_CAPACITY_RANGE[1]
        for node in instance.nodes
    )


@pytest.mark.parametrize("profile", PROFILES)
def test_generate_instance_oversubscribes_each_resource_by_the_factor(
    profile: LoadProfile,
) -> None:
    instance = _profiled_instance(profile)

    cpu_capacity = math.fsum(node.cpu_capacity for node in instance.nodes)
    ram_capacity = math.fsum(node.ram_capacity for node in instance.nodes)
    cpu_demand = math.fsum(container.cpu for container in instance.containers)
    ram_demand = math.fsum(container.ram for container in instance.containers)

    assert cpu_demand == pytest.approx(OVERSUBSCRIPTION * cpu_capacity)
    assert ram_demand == pytest.approx(OVERSUBSCRIPTION * ram_capacity)


def test_generate_instance_keeps_every_demand_strictly_positive() -> None:
    instance = generate_instance(VALID_SPEC, make_rng(SEED))

    assert all(container.cpu > 0.0 and container.ram > 0.0 for container in instance.containers)


def test_generate_instance_separates_the_profiles_by_demand_dispersion() -> None:
    dispersions = {
        profile: _demand_dispersions(_profiled_instance(profile)) for profile in LoadProfile
    }
    cpu_heavy_cpu, cpu_heavy_ram = dispersions[LoadProfile.CPU_HEAVY]
    ram_heavy_cpu, ram_heavy_ram = dispersions[LoadProfile.RAM_HEAVY]
    mixed_cpu, mixed_ram = dispersions[LoadProfile.MIXED]

    assert cpu_heavy_cpu < cpu_heavy_ram
    assert ram_heavy_cpu > ram_heavy_ram
    assert math.isclose(mixed_cpu, mixed_ram, rel_tol=MIXED_DISPERSION_TOLERANCE)


def test_generate_instance_reproduces_from_equal_generator_state() -> None:
    first = generate_instance(VALID_SPEC, make_rng(SEED))
    second = generate_instance(VALID_SPEC, make_rng(SEED))

    assert first == second


@pytest.mark.parametrize(("nodes", "containers", "profile"), VALIDATION_CASES)
def test_generate_instance_output_passes_validation(
    nodes: int, containers: int, profile: LoadProfile
) -> None:
    instance = generate_instance(
        replace(VALID_SPEC, nodes=nodes, containers=containers, load_profile=profile),
        make_rng(SEED),
    )

    validate_instance(instance)
