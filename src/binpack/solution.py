"""Solution value types, feasibility, and utilisation."""

import math
from dataclasses import dataclass

from binpack.model import Container, Instance


@dataclass(frozen=True)
class Assignment:
    """The containers launched on one node."""

    node_id: str
    container_ids: tuple[str, ...]


@dataclass(frozen=True)
class Solution:
    """A placement: per-node assignments plus the containers left unlaunched."""

    assignments: tuple[Assignment, ...]
    unassigned: tuple[str, ...]


@dataclass(frozen=True)
class Utilization:
    """The fraction of CPU and RAM consumed, each in ``[0, 1]``."""

    cpu: float
    ram: float


def is_feasible(instance: Instance, solution: Solution) -> bool:
    """Report whether the solution is accepted by the solution invariants."""
    from binpack.shared.validation import InvalidSolutionError, validate_solution

    try:
        validate_solution(instance, solution)
    except InvalidSolutionError:
        return False
    return True


def utilization(instance: Instance, solution: Solution) -> Utilization:
    """Return the cluster-wide fraction of CPU and RAM consumed."""
    containers_by_id = _containers_by_id(instance, solution)
    launched_cpu, launched_ram = _demand(
        containers_by_id,
        tuple(
            container_id
            for assignment in solution.assignments
            for container_id in assignment.container_ids
        ),
    )
    total_cpu = math.fsum(node.cpu_capacity for node in instance.nodes)
    total_ram = math.fsum(node.ram_capacity for node in instance.nodes)
    return Utilization(
        cpu=_fraction(launched_cpu, total_cpu),
        ram=_fraction(launched_ram, total_ram),
    )


def node_utilization(instance: Instance, solution: Solution, node_id: str) -> Utilization:
    """Return the fraction of CPU and RAM consumed on one node."""
    nodes_by_id = {node.id: node for node in instance.nodes}
    node = nodes_by_id[node_id]
    containers_by_id = _containers_by_id(instance, solution)
    container_ids = tuple(
        container_id
        for assignment in solution.assignments
        if assignment.node_id == node_id
        for container_id in assignment.container_ids
    )
    cpu, ram = _demand(containers_by_id, container_ids)
    return Utilization(
        cpu=_fraction(cpu, node.cpu_capacity),
        ram=_fraction(ram, node.ram_capacity),
    )


def _containers_by_id(instance: Instance, solution: Solution) -> dict[str, Container]:
    """Return the instance's containers, rejecting any solution id the instance lacks."""
    from binpack.shared.validation import InvalidSolutionError

    containers_by_id = {container.id: container for container in instance.containers}
    referenced = [
        container_id
        for assignment in solution.assignments
        for container_id in assignment.container_ids
    ]
    referenced.extend(solution.unassigned)
    for container_id in referenced:
        if container_id not in containers_by_id:
            raise InvalidSolutionError(f"container {container_id!r} is unknown to the instance")
    return containers_by_id


def _demand(
    containers_by_id: dict[str, Container], container_ids: tuple[str, ...]
) -> tuple[float, float]:
    """Return the summed CPU and RAM demand of the containers."""
    cpu = math.fsum(containers_by_id[container_id].cpu for container_id in container_ids)
    ram = math.fsum(containers_by_id[container_id].ram for container_id in container_ids)
    return cpu, ram


def _fraction(consumed: float, capacity: float) -> float:
    """Return consumed over capacity, or ``0.0`` when capacity is zero."""
    return consumed / capacity if capacity > 0.0 else 0.0
