"""Running a set of algorithms over one instance."""

from collections.abc import Sequence
from functools import partial

from binpack.algorithms import get_algorithm
from binpack.metrics import evaluate
from binpack.model import Instance
from binpack.results import AlgorithmResult, ExperimentRun, QualityMetrics
from binpack.shared.rng import seed_sequence
from binpack.shared.timing import measure


def run_experiment(
    instance: Instance, algorithms: Sequence[str], runs: int, seed: int
) -> ExperimentRun:
    """Return the solves and metrics of every requested algorithm and run."""
    if runs < 1:
        raise ValueError("runs must be at least one")
    for name in algorithms:
        # Resolve every name before the first solve, so a rejected request leaves no work.
        get_algorithm(name)
    results: list[AlgorithmResult] = []
    metrics: list[QualityMetrics] = []
    for name in algorithms:
        for generator in seed_sequence(seed, runs):
            algorithm = get_algorithm(name)
            timed = measure(partial(algorithm.solve, instance, generator))
            result = AlgorithmResult(
                algorithm=name,
                solution=timed.value,
                seed=seed,
                runtime_seconds=timed.elapsed_seconds,
            )
            results.append(result)
            metrics.append(evaluate(instance, result.solution, result.runtime_seconds))
    return ExperimentRun(instance=instance, results=tuple(results), metrics=tuple(metrics))
