"""Quality metrics derived from a solution."""

import statistics
from collections.abc import Sequence

from binpack.model import Instance
from binpack.objective import objective_value
from binpack.results import QualityMetrics, StabilityReport
from binpack.solution import Solution, utilization


def evaluate(instance: Instance, solution: Solution, runtime_seconds: float) -> QualityMetrics:
    """Return the quality indicators of the solution."""
    objective = objective_value(instance, solution)
    cluster_utilization = utilization(instance, solution)
    launched = sum(len(assignment.container_ids) for assignment in solution.assignments)
    containers_by_id = {container.id: container for container in instance.containers}
    priority_sum = sum(
        containers_by_id[container_id].priority
        for assignment in solution.assignments
        for container_id in assignment.container_ids
    )
    served_fraction = launched / len(instance.containers) if instance.containers else 0.0
    return QualityMetrics(
        launched=launched,
        priority_sum=priority_sum,
        served_fraction=served_fraction,
        cpu_utilization=cluster_utilization.cpu,
        ram_utilization=cluster_utilization.ram,
        objective_value=objective,
        runtime_seconds=runtime_seconds,
    )


def aggregate(runs: Sequence[QualityMetrics]) -> StabilityReport:
    """Return the stability report of the supplied runs of one algorithm."""
    if not runs:
        raise ValueError("at least one run is required")
    launched = [run.launched for run in runs]
    objective = [run.objective_value for run in runs]
    return StabilityReport(
        runs=len(runs),
        launched_mean=statistics.fmean(launched),
        launched_std=statistics.pstdev(launched),
        objective_mean=statistics.fmean(objective),
        objective_std=statistics.pstdev(objective),
    )
