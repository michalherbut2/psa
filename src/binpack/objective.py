"""Objective value, count weight, and cost of a solution."""

import math

from binpack.constants import PRIORITY_MAX
from binpack.model import Container, Instance
from binpack.solution import Solution

_COUNT_WEIGHT_OFFSET = 1


def count_weight(instance: Instance) -> float:
    """Return the weight balancing the launched count against the priority sum."""
    return float(PRIORITY_MAX * len(instance.containers) + _COUNT_WEIGHT_OFFSET)


def objective_value(instance: Instance, solution: Solution) -> float:
    """Return the weighted objective value of the solution."""
    containers_by_id = _containers_by_id(instance, solution)
    weight = count_weight(instance)
    return math.fsum(
        weight + containers_by_id[container_id].priority
        for assignment in solution.assignments
        for container_id in assignment.container_ids
    )


def cost(instance: Instance, solution: Solution) -> int:
    """Return the number of submitted containers left unlaunched."""
    launched = {
        container_id
        for assignment in solution.assignments
        for container_id in assignment.container_ids
    }
    return sum(1 for container in instance.containers if container.id not in launched)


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
