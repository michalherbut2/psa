"""Invariant checks for instances and solutions."""

import math

from binpack.constants import PRIORITY_MAX, PRIORITY_MIN
from binpack.model import Container, Instance
from binpack.solution import Solution


class ValidationError(Exception):
    """Base class for every invariant violation."""


class InvalidInstanceError(ValidationError):
    """An instance violates an invariant."""


class InvalidSolutionError(ValidationError):
    """A solution violates an invariant."""


def _require_known_container(container_id: str, containers_by_id: dict[str, Container]) -> None:
    """Raise ``InvalidSolutionError`` when the container is unknown to the instance."""
    if container_id not in containers_by_id:
        raise InvalidSolutionError(f"container {container_id!r} is unknown to the instance")


def validate_instance(instance: Instance) -> None:
    """Raise ``InvalidInstanceError`` when the instance violates an invariant."""
    node_ids = [node.id for node in instance.nodes]
    if len(set(node_ids)) != len(node_ids):
        raise InvalidInstanceError("node identifiers must be unique")
    container_ids = [container.id for container in instance.containers]
    if len(set(container_ids)) != len(container_ids):
        raise InvalidInstanceError("container identifiers must be unique")
    for node in instance.nodes:
        if node.cpu_capacity <= 0 or node.ram_capacity <= 0:
            raise InvalidInstanceError(f"node {node.id!r} must have strictly positive capacities")
    for container in instance.containers:
        if container.cpu <= 0 or container.ram <= 0:
            raise InvalidInstanceError(
                f"container {container.id!r} must have strictly positive demands"
            )
        if (
            not isinstance(container.priority, int)
            or not PRIORITY_MIN <= container.priority <= PRIORITY_MAX
        ):
            raise InvalidInstanceError(
                f"container {container.id!r} priority must be an integer "
                f"on the {PRIORITY_MIN}-{PRIORITY_MAX} scale"
            )


def validate_solution(instance: Instance, solution: Solution) -> None:
    """Raise ``InvalidSolutionError`` when the solution violates an invariant."""
    nodes_by_id = {node.id: node for node in instance.nodes}
    containers_by_id = {container.id: container for container in instance.containers}

    seen_node_ids: set[str] = set()
    launched: list[str] = []
    for assignment in solution.assignments:
        if assignment.node_id not in nodes_by_id:
            raise InvalidSolutionError(f"node {assignment.node_id!r} is unknown to the instance")
        if assignment.node_id in seen_node_ids:
            raise InvalidSolutionError(
                f"node {assignment.node_id!r} appears in more than one assignment"
            )
        seen_node_ids.add(assignment.node_id)
        for container_id in assignment.container_ids:
            _require_known_container(container_id, containers_by_id)
            launched.append(container_id)
    for container_id in solution.unassigned:
        _require_known_container(container_id, containers_by_id)

    placed = launched + list(solution.unassigned)
    expected_container_ids = set(containers_by_id)
    if len(placed) != len(expected_container_ids) or set(placed) != expected_container_ids:
        raise InvalidSolutionError(
            "every container must appear exactly once across assignments and unassigned"
        )

    for assignment in solution.assignments:
        node = nodes_by_id[assignment.node_id]
        cpu = math.fsum(
            containers_by_id[container_id].cpu for container_id in assignment.container_ids
        )
        ram = math.fsum(
            containers_by_id[container_id].ram for container_id in assignment.container_ids
        )
        if cpu > node.cpu_capacity:
            raise InvalidSolutionError(f"node {node.id!r} CPU demand exceeds its capacity")
        if ram > node.ram_capacity:
            raise InvalidSolutionError(f"node {node.id!r} RAM demand exceeds its capacity")
