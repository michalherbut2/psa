"""Behaviour of the experiment report aggregation and plot."""

from collections.abc import Sequence
from pathlib import Path

import matplotlib
import pandas
import pytest
from matplotlib.container import ErrorbarContainer
from matplotlib.figure import Figure

from binpack.experiments.report import plot_comparison, summarize
from binpack.model import Instance
from binpack.results import AlgorithmResult, ExperimentRun, QualityMetrics
from binpack.solution import Solution

SEED = 2024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
ALGORITHM_AXIS_LABEL = "algorytm"
LAUNCHED_AXIS_LABEL = "uruchomione kontenery (średnia ± odchylenie standardowe)"
COMPARISON_TITLE = "Uruchomione kontenery według algorytmu"
INSTANCE = Instance(name="report", nodes=(), containers=())
SOLUTION = Solution(assignments=(), unassigned=())
COLUMNS = [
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
]


def _metrics(
    launched: int, objective: float, cpu: float, ram: float, runtime: float
) -> QualityMetrics:
    """Return metrics carrying the quantities the report aggregates."""
    return QualityMetrics(
        launched=launched,
        priority_sum=launched,
        served_fraction=0.0,
        cpu_utilization=cpu,
        ram_utilization=ram,
        objective_value=objective,
        runtime_seconds=runtime,
    )


def _run(pairs: Sequence[tuple[str, QualityMetrics]]) -> ExperimentRun:
    """Return a run holding one result per algorithm and metrics pair."""
    return ExperimentRun(
        instance=INSTANCE,
        results=tuple(
            AlgorithmResult(
                algorithm=name,
                solution=SOLUTION,
                seed=SEED,
                runtime_seconds=metrics.runtime_seconds,
            )
            for name, metrics in pairs
        ),
        metrics=tuple(metrics for _, metrics in pairs),
    )


ALPHA_FIRST = _metrics(launched=1, objective=10.0, cpu=0.25, ram=0.5, runtime=0.5)
ALPHA_SECOND = _metrics(launched=3, objective=12.0, cpu=0.75, ram=0.25, runtime=0.25)
BETA_FIRST = _metrics(launched=2, objective=20.0, cpu=0.125, ram=0.5, runtime=1.0)
BETA_SECOND = _metrics(launched=4, objective=22.0, cpu=0.375, ram=0.5, runtime=0.5)

UNORDERED_RUNS = [
    _run([("beta", BETA_FIRST), ("alpha", ALPHA_FIRST)]),
    _run([("beta", BETA_SECOND), ("alpha", ALPHA_SECOND)]),
]
MISALIGNED_RUN = ExperimentRun(
    instance=INSTANCE,
    results=(
        AlgorithmResult(algorithm="alpha", solution=SOLUTION, seed=SEED, runtime_seconds=0.5),
    ),
    metrics=(),
)
PLOT_FRAME = pandas.DataFrame(
    {
        "algorithm": ["alpha", "beta"],
        "launched_mean": [2.0, 3.0],
        "launched_std": [1.0, 0.5],
    }
)


def test_aggregates_each_algorithm_into_one_row_in_the_declared_columns() -> None:
    frame = summarize(UNORDERED_RUNS)

    assert list(frame.columns) == COLUMNS
    assert frame["algorithm"].tolist() == ["alpha", "beta"]
    assert frame["runs"].tolist() == [2, 2]
    assert frame["launched_mean"].tolist() == [2.0, 3.0]
    assert frame["launched_std"].tolist() == [1.0, 1.0]
    assert frame["objective_mean"].tolist() == [11.0, 21.0]
    assert frame["objective_std"].tolist() == [1.0, 1.0]
    assert frame["cpu_utilization_mean"].tolist() == [0.5, 0.25]
    assert frame["ram_utilization_mean"].tolist() == [0.375, 0.5]
    assert frame["runtime_mean"].tolist() == [0.375, 0.75]
    assert frame["runtime_std"].tolist() == [0.125, 0.25]


def test_declares_the_aggregated_column_types() -> None:
    frame = summarize(UNORDERED_RUNS)

    assert pandas.api.types.is_string_dtype(frame["algorithm"])
    assert pandas.api.types.is_integer_dtype(frame["runs"])
    for column in COLUMNS[2:]:
        assert pandas.api.types.is_float_dtype(frame[column])


def test_returns_an_empty_frame_with_the_declared_columns() -> None:
    frame = summarize([])

    assert frame.empty
    assert list(frame.columns) == COLUMNS


def test_rejects_a_run_with_misaligned_results_and_metrics() -> None:
    with pytest.raises(ValueError):
        summarize([UNORDERED_RUNS[0], MISALIGNED_RUN])


def test_plot_comparison_bars_the_launched_mean_with_a_labelled_figure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figures: list[Figure] = []
    real_close = plt.close
    monkeypatch.setattr(plt, "close", figures.append)
    path = tmp_path / "nested" / "comparison.png"
    try:
        result = plot_comparison(PLOT_FRAME, path)

        assert result is None
        assert path.read_bytes().startswith(PNG_MAGIC)
        assert path.stat().st_size > len(PNG_MAGIC)
        (figure,) = figures
        (axes,) = figure.axes
        assert [tick.get_text() for tick in axes.get_xticklabels()] == ["alpha", "beta"]
        assert [bar.get_height() for bar in axes.patches] == [2.0, 3.0]
        (errorbars,) = [
            container for container in axes.containers if isinstance(container, ErrorbarContainer)
        ]
        (extents,) = errorbars.lines[2]
        assert [tuple(point[1] for point in segment) for segment in extents.get_segments()] == [
            (1.0, 3.0),
            (2.5, 3.5),
        ]
        assert axes.get_xlabel() == ALGORITHM_AXIS_LABEL
        assert axes.get_ylabel() == LAUNCHED_AXIS_LABEL
        assert axes.get_title() == COMPARISON_TITLE
    finally:
        monkeypatch.setattr(plt, "close", real_close)
        for open_figure in figures:
            real_close(open_figure)
