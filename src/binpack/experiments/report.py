"""Aggregation and plotting of experiment results."""

import statistics
from collections.abc import Sequence
from pathlib import Path

import pandas

from binpack.results import ExperimentRun, QualityMetrics

_COLUMNS: tuple[str, ...] = (
    "algorithm",
    "runs",
    "launched_mean",
    "launched_std",
    "objective_mean",
    "objective_std",
    "cpu_utilization_mean",
    "ram_utilization_mean",
    "runtime_mean",
    "runtime_std",
)
_ALGORITHM_AXIS_LABEL = "algorytm"
_LAUNCHED_AXIS_LABEL = "uruchomione kontenery (średnia ± odchylenie standardowe)"
_COMPARISON_TITLE = "Uruchomione kontenery według algorytmu"


def summarize(runs: Sequence[ExperimentRun]) -> pandas.DataFrame:
    """Return one aggregate row per algorithm across the supplied runs."""
    grouped = _grouped(runs)
    rows = [_row(name, grouped[name]) for name in sorted(grouped)]
    return pandas.DataFrame(rows, columns=list(_COLUMNS))


def plot_comparison(frame: pandas.DataFrame, path: Path) -> None:
    """Write a PNG comparison plot to ``path``."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    figure, axes = plt.subplots()
    try:
        axes.bar(frame["algorithm"], frame["launched_mean"], yerr=frame["launched_std"])
        axes.set_xlabel(_ALGORITHM_AXIS_LABEL)
        axes.set_ylabel(_LAUNCHED_AXIS_LABEL)
        axes.set_title(_COMPARISON_TITLE)
        figure.savefig(path)
    finally:
        plt.close(figure)


def _grouped(runs: Sequence[ExperimentRun]) -> dict[str, list[QualityMetrics]]:
    """Return every run's metrics grouped by algorithm, rejecting a misaligned run."""
    grouped: dict[str, list[QualityMetrics]] = {}
    for run in runs:
        if len(run.results) != len(run.metrics):
            raise ValueError("results and metrics must have the same length")
        for result, metrics in zip(run.results, run.metrics, strict=True):
            grouped.setdefault(result.algorithm, []).append(metrics)
    return grouped


def _row(name: str, metrics: Sequence[QualityMetrics]) -> dict[str, object]:
    """Return the aggregate row of one algorithm's metrics."""
    launched = [metric.launched for metric in metrics]
    objective = [metric.objective_value for metric in metrics]
    runtime = [metric.runtime_seconds for metric in metrics]
    return {
        "algorithm": name,
        "runs": len(metrics),
        "launched_mean": statistics.fmean(launched),
        "launched_std": statistics.pstdev(launched),
        "objective_mean": statistics.fmean(objective),
        "objective_std": statistics.pstdev(objective),
        "cpu_utilization_mean": statistics.fmean(metric.cpu_utilization for metric in metrics),
        "ram_utilization_mean": statistics.fmean(metric.ram_utilization for metric in metrics),
        "runtime_mean": statistics.fmean(runtime),
        "runtime_std": statistics.pstdev(runtime),
    }
