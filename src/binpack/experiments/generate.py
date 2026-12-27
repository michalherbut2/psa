"""Synthetic instance generation."""

import math
from dataclasses import dataclass
from enum import Enum, auto

import numpy

from binpack.constants import (
    CPU_CAPACITY_MAX,
    CPU_CAPACITY_MIN,
    OVERSUBSCRIPTION_FACTOR,
    PRIORITY_MAX,
    PRIORITY_MIN,
    RAM_CAPACITY_MAX,
    RAM_CAPACITY_MIN,
)
from binpack.model import Container, Instance, Node


class LoadProfile(Enum):
    """The shape of the demand distribution."""

    CPU_HEAVY = auto()
    RAM_HEAVY = auto()
    MIXED = auto()


_WEIGHT_RANGES: dict[LoadProfile, tuple[tuple[float, float], tuple[float, float]]] = {
    LoadProfile.MIXED: ((0.75, 1.25), (0.75, 1.25)),
    LoadProfile.CPU_HEAVY: ((1.5, 3.0), (0.25, 0.75)),
    LoadProfile.RAM_HEAVY: ((0.25, 0.75), (1.5, 3.0)),
}


@dataclass(frozen=True)
class InstanceSpec:
    """The size, priority range, and load profile of an instance to generate."""

    containers: int
    nodes: int
    priority_range: tuple[int, int]
    load_profile: LoadProfile


def generate_instance(spec: InstanceSpec, rng: numpy.random.Generator) -> Instance:
    """Return an instance matching the spec."""
    _require_valid_spec(spec)
    nodes = _draw_nodes(spec, rng)
    priorities = _draw_priorities(spec, rng)
    cpu_bounds, ram_bounds = _WEIGHT_RANGES[spec.load_profile]
    cpu_weights = _draw_weights(spec.containers, cpu_bounds, rng)
    ram_weights = _draw_weights(spec.containers, ram_bounds, rng)
    cpu_total = OVERSUBSCRIPTION_FACTOR * math.fsum(node.cpu_capacity for node in nodes)
    ram_total = OVERSUBSCRIPTION_FACTOR * math.fsum(node.ram_capacity for node in nodes)
    cpu_demands = _scaled_demands(cpu_weights, cpu_total)
    ram_demands = _scaled_demands(ram_weights, ram_total)
    containers = tuple(
        Container(
            id=f"c{index}",
            cpu=cpu_demands[index],
            ram=ram_demands[index],
            priority=priorities[index],
        )
        for index in range(spec.containers)
    )
    return Instance(
        name=f"generated-{spec.nodes}n-{spec.containers}c-{spec.load_profile.name}",
        nodes=nodes,
        containers=containers,
    )


def _require_valid_spec(spec: InstanceSpec) -> None:
    """Raise ``ValueError`` when the spec cannot produce a valid instance."""
    if spec.nodes <= 0:
        raise ValueError("node count must be strictly positive")
    if spec.containers <= 0:
        raise ValueError("container count must be strictly positive")
    low, high = spec.priority_range
    if low > high:
        raise ValueError("priority range is inverted")
    if low < PRIORITY_MIN or high > PRIORITY_MAX:
        raise ValueError(f"priority range must lie on the {PRIORITY_MIN}-{PRIORITY_MAX} scale")


def _draw_nodes(spec: InstanceSpec, rng: numpy.random.Generator) -> tuple[Node, ...]:
    """Draw one CPU and one RAM capacity per node, in node order."""
    return tuple(
        Node(
            id=f"n{index}",
            cpu_capacity=float(rng.uniform(CPU_CAPACITY_MIN, CPU_CAPACITY_MAX)),
            ram_capacity=float(rng.uniform(RAM_CAPACITY_MIN, RAM_CAPACITY_MAX)),
        )
        for index in range(spec.nodes)
    )


def _draw_priorities(spec: InstanceSpec, rng: numpy.random.Generator) -> tuple[int, ...]:
    """Draw one priority per container from the inclusive spec range."""
    low, high = spec.priority_range
    return tuple(
        int(priority) for priority in rng.integers(low, high, size=spec.containers, endpoint=True)
    )


def _draw_weights(
    count: int, bounds: tuple[float, float], rng: numpy.random.Generator
) -> tuple[float, ...]:
    """Draw one demand weight per container from the band."""
    low, high = bounds
    return tuple(float(weight) for weight in rng.uniform(low, high, size=count))


def _scaled_demands(weights: tuple[float, ...], total: float) -> tuple[float, ...]:
    """Scale the weights so their sum is ``total``."""
    factor = total / math.fsum(weights)
    return tuple(weight * factor for weight in weights)
