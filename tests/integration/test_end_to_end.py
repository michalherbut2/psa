"""End-to-end composition of generation, the FFD solve, persistence, and reporting."""

import statistics
from pathlib import Path

import pytest

from binpack.experiments.generate import InstanceSpec, LoadProfile, generate_instance
from binpack.experiments.report import plot_comparison, summarize
from binpack.experiments.runner import run_experiment
from binpack.metrics import aggregate, evaluate
from binpack.objective import cost
from binpack.shared.rng import make_rng
from binpack.shared.serialization import dump_result, load_result
from binpack.shared.validation import validate_instance, validate_solution
from binpack.solution import is_feasible

ALGORITHM = "ffd"
SEED = 2024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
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
CASES = [
    pytest.param(LoadProfile.MIXED, 5, 200, 30, id="mixed-5n-200c-30r"),
    pytest.param(LoadProfile.CPU_HEAVY, 3, 50, 3, id="cpu-heavy-3n-50c-3r"),
    pytest.param(LoadProfile.RAM_HEAVY, 3, 50, 3, id="ram-heavy-3n-50c-3r"),
    pytest.param(LoadProfile.MIXED, 3, 50, 3, id="mixed-3n-50c-3r"),
]


@pytest.mark.parametrize(("profile", "nodes", "containers", "runs"), CASES)
def test_composes_the_ffd_pipeline_end_to_end(
    profile: LoadProfile, nodes: int, containers: int, runs: int, tmp_path: Path
) -> None:
    spec = InstanceSpec(
        containers=containers,
        nodes=nodes,
        priority_range=(1, 5),
        load_profile=profile,
    )
    instance = generate_instance(spec, make_rng(SEED))
    validate_instance(instance)

    run = run_experiment(instance, [ALGORITHM], runs, SEED)

    assert run.instance == instance
    assert len(run.results) == runs
    assert len(run.metrics) == runs
    assert [result.algorithm for result in run.results] == [ALGORITHM] * runs
    assert [result.seed for result in run.results] == [SEED] * runs

    for result, metrics in zip(run.results, run.metrics, strict=True):
        validate_solution(instance, result.solution)
        assert is_feasible(instance, result.solution)
        assert metrics == evaluate(instance, result.solution, result.runtime_seconds)
        assert metrics.served_fraction == metrics.launched / len(instance.containers)
        assert cost(instance, result.solution) == len(instance.containers) - metrics.launched

    document = tmp_path / "run.json"
    dump_result(run, document)
    assert load_result(document) == run

    frame = summarize([run])
    assert list(frame.columns) == COLUMNS
    row = frame.iloc[0]
    assert row["algorithm"] == ALGORITHM

    report = aggregate(run.metrics)
    assert row["runs"] == report.runs
    assert row["launched_mean"] == report.launched_mean
    assert row["launched_std"] == report.launched_std
    assert row["objective_mean"] == report.objective_mean
    assert row["objective_std"] == report.objective_std

    launched = [metrics.launched for metrics in run.metrics]
    objective = [metrics.objective_value for metrics in run.metrics]
    runtime = [metrics.runtime_seconds for metrics in run.metrics]
    assert row["launched_mean"] == statistics.fmean(launched)
    assert row["launched_std"] == statistics.pstdev(launched)
    assert row["objective_mean"] == statistics.fmean(objective)
    assert row["objective_std"] == statistics.pstdev(objective)
    assert row["cpu_utilization_mean"] == statistics.fmean(
        metrics.cpu_utilization for metrics in run.metrics
    )
    assert row["ram_utilization_mean"] == statistics.fmean(
        metrics.ram_utilization for metrics in run.metrics
    )
    assert row["runtime_mean"] == statistics.fmean(runtime)
    assert row["runtime_std"] == statistics.pstdev(runtime)

    chart = tmp_path / "reports" / "comparison.png"
    assert plot_comparison(frame, chart) is None
    assert chart.read_bytes().startswith(PNG_MAGIC)
    assert chart.stat().st_size > len(PNG_MAGIC)
