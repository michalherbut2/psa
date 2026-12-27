"""First Fit Decreasing, the greedy baseline."""

import math

import numpy

from binpack.algorithms.base import Algorithm
from binpack.model import Container, Instance, Node
from binpack.solution import Assignment, Solution

_DIGITS = "0123456789"
_NO_SUFFIX = -1


class FirstFitDecreasing(Algorithm):
    """Place each container, largest demand first, on the first node that fits."""

    name = "ffd"

    def solve(self, instance: Instance, rng: numpy.random.Generator) -> Solution:
        """Return the greedy placement."""
        if not instance.containers:
            return Solution(assignments=(), unassigned=())
        if not instance.nodes:
            return Solution(
                assignments=(),
                unassigned=tuple(sorted(container.id for container in instance.containers)),
            )
        total_cpu = math.fsum(node.cpu_capacity for node in instance.nodes)
        total_ram = math.fsum(node.ram_capacity for node in instance.nodes)
        ordered = sorted(
            instance.containers,
            key=lambda container: (
                -_dominant_demand(container, total_cpu, total_ram),
                _identifier_key(container.id),
            ),
        )
        placed: dict[str, list[Container]] = {node.id: [] for node in instance.nodes}
        unassigned: list[str] = []
        for container in ordered:
            node = _first_fitting_node(instance.nodes, placed, container)
            if node is None:
                unassigned.append(container.id)
            else:
                placed[node.id].append(container)
        assignments = tuple(
            Assignment(
                node_id=node.id,
                container_ids=tuple(
                    sorted((member.id for member in placed[node.id]), key=_identifier_key)
                ),
            )
            for node in instance.nodes
            if placed[node.id]
        )
        return Solution(
            assignments=assignments,
            unassigned=tuple(sorted(unassigned, key=_identifier_key)),
        )


def _identifier_key(identifier: str) -> tuple[str, int, str]:
    """Return the key ordering an identifier by its prefix and numeric suffix."""
    prefix = identifier.rstrip(_DIGITS)
    suffix = identifier[len(prefix) :]
    return (prefix, int(suffix) if suffix else _NO_SUFFIX, identifier)


def _dominant_demand(container: Container, total_cpu: float, total_ram: float) -> float:
    """Return the container's largest share of the cluster's total capacity."""
    return max(container.cpu / total_cpu, container.ram / total_ram)


def _first_fitting_node(
    nodes: tuple[Node, ...],
    placed: dict[str, list[Container]],
    container: Container,
) -> Node | None:
    """Return the first node whose remaining capacity accommodates the container."""
    for node in nodes:
        group = (*placed[node.id], container)
        cpu = math.fsum(member.cpu for member in group)
        ram = math.fsum(member.ram for member in group)
        if cpu <= node.cpu_capacity and ram <= node.ram_capacity:
            return node
    return None
