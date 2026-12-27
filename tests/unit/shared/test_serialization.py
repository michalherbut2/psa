"""Round-trip and shape strictness of the JSON persistence helpers."""

import json
from pathlib import Path

import pytest

from binpack.model import Container, Instance, Node
from binpack.results import AlgorithmResult, ExperimentRun, QualityMetrics
from binpack.shared.serialization import (
    dump_instance,
    dump_result,
    load_instance,
    load_result,
)
from binpack.solution import Assignment, Solution


def without(document: dict[str, object], key: str) -> dict[str, object]:
    """Return a copy of the document without one key."""
    return {name: value for name, value in document.items() if name != key}


def write_document(document: object, path: Path) -> Path:
    """Write a JSON document to the path and return it."""
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def run_with_result(**changes: object) -> dict[str, object]:
    """Return the valid run document with its single result overridden."""
    return {**RUN_DOCUMENT, "results": [{**ALGORITHM_RESULT_DOCUMENT, **changes}]}


def run_with_solution(**changes: object) -> dict[str, object]:
    """Return the valid run document with its single result's solution overridden."""
    return run_with_result(solution={**SOLUTION_DOCUMENT, **changes})


def run_with_assignment(**changes: object) -> dict[str, object]:
    """Return the valid run document with its single assignment overridden."""
    return run_with_solution(assignments=[{**ASSIGNMENT_DOCUMENT, **changes}])


def run_with_metrics(**changes: object) -> dict[str, object]:
    """Return the valid run document with its single metrics record overridden."""
    return {**RUN_DOCUMENT, "metrics": [{**METRICS_DOCUMENT, **changes}]}


NODE = Node(id="n0", cpu_capacity=4.0, ram_capacity=8192.0)
OTHER_NODE = Node(id="n1", cpu_capacity=8.0, ram_capacity=16384.0)
CONTAINER = Container(id="c0", cpu=1.0, ram=1024.0, priority=1)
FRACTIONAL_CONTAINER = Container(id="c1", cpu=0.1, ram=0.25, priority=5)
INSTANCE = Instance(
    name="valid",
    nodes=(NODE, OTHER_NODE),
    containers=(CONTAINER, FRACTIONAL_CONTAINER),
)
EMPTY_INSTANCE = Instance(name="empty", nodes=(), containers=())
AWKWARD_INSTANCE = Instance(
    name="awkward-ąę",
    nodes=(Node(id="n0", cpu_capacity=1 / 3, ram_capacity=8192.0),),
    containers=(Container(id="c0", cpu=1 / 3, ram=0.1, priority=2),),
)

NODE_DOCUMENT: dict[str, object] = {
    "id": "n0",
    "cpu_capacity": 4.0,
    "ram_capacity": 8192.0,
}
OTHER_NODE_DOCUMENT: dict[str, object] = {
    "id": "n1",
    "cpu_capacity": 8.0,
    "ram_capacity": 16384.0,
}
CONTAINER_DOCUMENT: dict[str, object] = {
    "id": "c0",
    "cpu": 1.0,
    "ram": 1024.0,
    "priority": 1,
}
FRACTIONAL_CONTAINER_DOCUMENT: dict[str, object] = {
    "id": "c1",
    "cpu": 0.1,
    "ram": 0.25,
    "priority": 5,
}
INSTANCE_DOCUMENT: dict[str, object] = {
    "name": "valid",
    "nodes": [NODE_DOCUMENT, OTHER_NODE_DOCUMENT],
    "containers": [CONTAINER_DOCUMENT, FRACTIONAL_CONTAINER_DOCUMENT],
}
UNKNOWN_KEYS_DOCUMENT: dict[str, object] = {
    **INSTANCE_DOCUMENT,
    "unknown": "ignored",
    "nodes": [
        {**NODE_DOCUMENT, "unknown": 1},
        {**OTHER_NODE_DOCUMENT, "note": None},
    ],
    "containers": [
        {**CONTAINER_DOCUMENT, "unknown": []},
        {**FRACTIONAL_CONTAINER_DOCUMENT, "extra": True},
    ],
}

ASSIGNMENT = Assignment(node_id="n0", container_ids=("c0",))
SOLUTION = Solution(assignments=(ASSIGNMENT,), unassigned=("c1",))
ALGORITHM_RESULT = AlgorithmResult(
    algorithm="ffd",
    solution=SOLUTION,
    seed=7,
    runtime_seconds=0.1,
)
METRICS = QualityMetrics(
    launched=1,
    priority_sum=1,
    served_fraction=0.5,
    cpu_utilization=0.25,
    ram_utilization=1 / 3,
    objective_value=11.0,
    runtime_seconds=0.1,
)
RUN = ExperimentRun(instance=INSTANCE, results=(ALGORITHM_RESULT,), metrics=(METRICS,))
EMPTY_RUN = ExperimentRun(instance=EMPTY_INSTANCE, results=(), metrics=())

ASSIGNMENT_DOCUMENT: dict[str, object] = {"node_id": "n0", "container_ids": ["c0"]}
SOLUTION_DOCUMENT: dict[str, object] = {
    "assignments": [ASSIGNMENT_DOCUMENT],
    "unassigned": ["c1"],
}
ALGORITHM_RESULT_DOCUMENT: dict[str, object] = {
    "algorithm": "ffd",
    "solution": SOLUTION_DOCUMENT,
    "seed": 7,
    "runtime_seconds": 0.1,
}
METRICS_DOCUMENT: dict[str, object] = {
    "launched": 1,
    "priority_sum": 1,
    "served_fraction": 0.5,
    "cpu_utilization": 0.25,
    "ram_utilization": 1 / 3,
    "objective_value": 11.0,
    "runtime_seconds": 0.1,
}
RUN_DOCUMENT: dict[str, object] = {
    "instance": INSTANCE_DOCUMENT,
    "results": [ALGORITHM_RESULT_DOCUMENT],
    "metrics": [METRICS_DOCUMENT],
}
UNKNOWN_KEYS_RUN_DOCUMENT: dict[str, object] = {
    **RUN_DOCUMENT,
    "unknown": "ignored",
    "instance": UNKNOWN_KEYS_DOCUMENT,
    "results": [
        {
            **ALGORITHM_RESULT_DOCUMENT,
            "unknown": 1,
            "solution": {
                **SOLUTION_DOCUMENT,
                "unknown": 2,
                "assignments": [{**ASSIGNMENT_DOCUMENT, "unknown": 3}],
            },
        }
    ],
    "metrics": [{**METRICS_DOCUMENT, "unknown": 4}],
}

INSTANCES = [
    pytest.param(INSTANCE, id="populated"),
    pytest.param(EMPTY_INSTANCE, id="empty"),
    pytest.param(AWKWARD_INSTANCE, id="awkward_floats"),
]

MALFORMED_INSTANCE_DOCUMENTS = [
    pytest.param(without(INSTANCE_DOCUMENT, "name"), id="missing_instance_name"),
    pytest.param(without(INSTANCE_DOCUMENT, "nodes"), id="missing_nodes"),
    pytest.param(without(INSTANCE_DOCUMENT, "containers"), id="missing_containers"),
    pytest.param([INSTANCE_DOCUMENT], id="top_level_array"),
    pytest.param("instance", id="top_level_string"),
    pytest.param({**INSTANCE_DOCUMENT, "name": 1}, id="name_not_string"),
    pytest.param({**INSTANCE_DOCUMENT, "name": None}, id="name_null"),
    pytest.param({**INSTANCE_DOCUMENT, "nodes": NODE_DOCUMENT}, id="nodes_not_array"),
    pytest.param({**INSTANCE_DOCUMENT, "containers": "c0"}, id="containers_not_array"),
    pytest.param({**INSTANCE_DOCUMENT, "nodes": ["n0"]}, id="node_not_object"),
    pytest.param({**INSTANCE_DOCUMENT, "containers": [0]}, id="container_not_object"),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [without(NODE_DOCUMENT, "id")]},
        id="missing_node_id",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [without(NODE_DOCUMENT, "cpu_capacity")]},
        id="missing_node_cpu_capacity",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [without(NODE_DOCUMENT, "ram_capacity")]},
        id="missing_node_ram_capacity",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [{**NODE_DOCUMENT, "id": 0}]},
        id="node_id_not_string",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [{**NODE_DOCUMENT, "cpu_capacity": "4.0"}]},
        id="node_cpu_capacity_not_number",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [{**NODE_DOCUMENT, "cpu_capacity": True}]},
        id="node_cpu_capacity_bool",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "nodes": [{**NODE_DOCUMENT, "ram_capacity": None}]},
        id="node_ram_capacity_null",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [without(CONTAINER_DOCUMENT, "id")]},
        id="missing_container_id",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [without(CONTAINER_DOCUMENT, "cpu")]},
        id="missing_container_cpu",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [without(CONTAINER_DOCUMENT, "ram")]},
        id="missing_container_ram",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [without(CONTAINER_DOCUMENT, "priority")]},
        id="missing_container_priority",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "id": 0}]},
        id="container_id_not_string",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "cpu": True}]},
        id="container_cpu_bool",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "ram": "1024"}]},
        id="container_ram_not_number",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "priority": 1.0}]},
        id="container_priority_not_integer",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "priority": True}]},
        id="container_priority_bool",
    ),
    pytest.param(
        {**INSTANCE_DOCUMENT, "containers": [{**CONTAINER_DOCUMENT, "priority": "1"}]},
        id="container_priority_not_string",
    ),
]

RUNS = [
    pytest.param(RUN, id="populated"),
    pytest.param(EMPTY_RUN, id="empty"),
]

MALFORMED_RUN_DOCUMENTS = [
    pytest.param(without(RUN_DOCUMENT, "instance"), id="missing_run_instance"),
    pytest.param(without(RUN_DOCUMENT, "results"), id="missing_run_results"),
    pytest.param(without(RUN_DOCUMENT, "metrics"), id="missing_run_metrics"),
    pytest.param(
        {**RUN_DOCUMENT, "results": [without(ALGORITHM_RESULT_DOCUMENT, "algorithm")]},
        id="missing_result_algorithm",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "results": [without(ALGORITHM_RESULT_DOCUMENT, "solution")]},
        id="missing_result_solution",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "results": [without(ALGORITHM_RESULT_DOCUMENT, "seed")]},
        id="missing_result_seed",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "results": [without(ALGORITHM_RESULT_DOCUMENT, "runtime_seconds")]},
        id="missing_result_runtime_seconds",
    ),
    pytest.param(
        run_with_result(solution=without(SOLUTION_DOCUMENT, "assignments")),
        id="missing_solution_assignments",
    ),
    pytest.param(
        run_with_result(solution=without(SOLUTION_DOCUMENT, "unassigned")),
        id="missing_solution_unassigned",
    ),
    pytest.param(
        run_with_solution(assignments=[without(ASSIGNMENT_DOCUMENT, "node_id")]),
        id="missing_assignment_node_id",
    ),
    pytest.param(
        run_with_solution(assignments=[without(ASSIGNMENT_DOCUMENT, "container_ids")]),
        id="missing_assignment_container_ids",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "launched")]},
        id="missing_metrics_launched",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "priority_sum")]},
        id="missing_metrics_priority_sum",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "served_fraction")]},
        id="missing_metrics_served_fraction",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "cpu_utilization")]},
        id="missing_metrics_cpu_utilization",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "ram_utilization")]},
        id="missing_metrics_ram_utilization",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "objective_value")]},
        id="missing_metrics_objective_value",
    ),
    pytest.param(
        {**RUN_DOCUMENT, "metrics": [without(METRICS_DOCUMENT, "runtime_seconds")]},
        id="missing_metrics_runtime_seconds",
    ),
    pytest.param([RUN_DOCUMENT], id="run_not_object"),
    pytest.param({**RUN_DOCUMENT, "instance": []}, id="instance_not_object"),
    pytest.param({**RUN_DOCUMENT, "results": {}}, id="results_not_array"),
    pytest.param({**RUN_DOCUMENT, "metrics": "none"}, id="metrics_not_array"),
    pytest.param({**RUN_DOCUMENT, "results": [0]}, id="result_not_object"),
    pytest.param({**RUN_DOCUMENT, "metrics": [0]}, id="metrics_record_not_object"),
    pytest.param(
        run_with_result(algorithm=1),
        id="result_algorithm_not_string",
    ),
    pytest.param(
        run_with_result(solution=[]),
        id="solution_not_object",
    ),
    pytest.param(
        run_with_result(seed=1.5),
        id="result_seed_not_integer",
    ),
    pytest.param(
        run_with_result(seed=True),
        id="result_seed_bool",
    ),
    pytest.param(
        run_with_result(runtime_seconds="0.1"),
        id="result_runtime_not_number",
    ),
    pytest.param(
        run_with_solution(assignments="n0"),
        id="assignments_not_array",
    ),
    pytest.param(
        run_with_solution(assignments=["n0"]),
        id="assignment_not_object",
    ),
    pytest.param(
        run_with_solution(unassigned="c1"),
        id="unassigned_not_array",
    ),
    pytest.param(
        run_with_solution(unassigned=[1]),
        id="unassigned_entry_not_string",
    ),
    pytest.param(
        run_with_assignment(node_id=0),
        id="assignment_node_id_not_string",
    ),
    pytest.param(
        run_with_assignment(container_ids="c0"),
        id="container_ids_not_array",
    ),
    pytest.param(
        run_with_assignment(container_ids=["c0", 1]),
        id="container_ids_entry_not_string",
    ),
    pytest.param(
        run_with_metrics(launched=1.0),
        id="launched_not_integer",
    ),
    pytest.param(
        run_with_metrics(launched=True),
        id="launched_bool",
    ),
    pytest.param(
        run_with_metrics(priority_sum="1"),
        id="priority_sum_not_integer",
    ),
    pytest.param(
        run_with_metrics(served_fraction="0.5"),
        id="served_fraction_not_number",
    ),
    pytest.param(
        run_with_metrics(cpu_utilization=None),
        id="cpu_utilization_null",
    ),
    pytest.param(
        run_with_metrics(ram_utilization=False),
        id="ram_utilization_bool",
    ),
    pytest.param(
        run_with_metrics(objective_value=[]),
        id="objective_value_not_number",
    ),
    pytest.param(
        run_with_metrics(runtime_seconds=None),
        id="metrics_runtime_not_number",
    ),
]


DOCUMENT_CASES = [
    pytest.param(INSTANCE, id="instance"),
    pytest.param(RUN, id="run"),
    pytest.param(EMPTY_INSTANCE, id="empty_instance"),
    pytest.param(EMPTY_RUN, id="empty_run"),
]


@pytest.mark.parametrize("value", DOCUMENT_CASES)
def test_dump_round_trips(value: Instance | ExperimentRun, tmp_path: Path) -> None:
    path = tmp_path / "document.json"

    if isinstance(value, Instance):
        dump_instance(value, path)
        loaded = load_instance(path)
    else:
        dump_result(value, path)
        loaded = load_result(path)

    assert loaded == value


@pytest.mark.parametrize("value", DOCUMENT_CASES)
def test_dump_creates_missing_parent_directories(
    value: Instance | ExperimentRun, tmp_path: Path
) -> None:
    path = tmp_path / "nested" / "deeper" / "document.json"

    if isinstance(value, Instance):
        dump_instance(value, path)
        loaded = load_instance(path)
    else:
        dump_result(value, path)
        loaded = load_result(path)

    assert loaded == value


@pytest.mark.parametrize("load", [load_instance, load_result], ids=["instance", "run"])
def test_load_raises_for_a_missing_file(load: object, tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load(tmp_path / "absent.json")  # type: ignore[operator]


def test_load_instance_ignores_unknown_keys(tmp_path: Path) -> None:
    path = write_document(UNKNOWN_KEYS_DOCUMENT, tmp_path / "instance.json")

    assert load_instance(path) == INSTANCE


def test_load_instance_coerces_integer_numbers_to_float(tmp_path: Path) -> None:
    document = {
        **INSTANCE_DOCUMENT,
        "nodes": [{**NODE_DOCUMENT, "cpu_capacity": 4}],
        "containers": [CONTAINER_DOCUMENT],
    }
    path = write_document(document, tmp_path / "instance.json")

    loaded = load_instance(path)

    assert loaded.nodes[0].cpu_capacity == NODE.cpu_capacity
    assert isinstance(loaded.nodes[0].cpu_capacity, float)


def test_load_instance_does_not_check_invariants(tmp_path: Path) -> None:
    document = {**INSTANCE_DOCUMENT, "nodes": [NODE_DOCUMENT, NODE_DOCUMENT]}
    path = write_document(document, tmp_path / "instance.json")

    assert load_instance(path).nodes == (NODE, NODE)


def test_load_instance_rejects_malformed_json(tmp_path: Path) -> None:
    path = tmp_path / "instance.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(ValueError):
        load_instance(path)


@pytest.mark.parametrize("document", MALFORMED_INSTANCE_DOCUMENTS)
def test_load_instance_rejects_malformed_documents(document: object, tmp_path: Path) -> None:
    path = write_document(document, tmp_path / "instance.json")

    with pytest.raises(ValueError):
        load_instance(path)


def test_load_result_ignores_unknown_keys(tmp_path: Path) -> None:
    path = write_document(UNKNOWN_KEYS_RUN_DOCUMENT, tmp_path / "run.json")

    assert load_result(path) == RUN


def test_load_result_coerces_integer_numbers_to_float(tmp_path: Path) -> None:
    path = write_document(run_with_metrics(served_fraction=1), tmp_path / "run.json")

    loaded = load_result(path)

    assert loaded.metrics[0].served_fraction == 1.0
    assert isinstance(loaded.metrics[0].served_fraction, float)


def test_load_result_does_not_check_length_alignment(tmp_path: Path) -> None:
    path = write_document({**RUN_DOCUMENT, "metrics": []}, tmp_path / "run.json")

    loaded = load_result(path)

    assert loaded.results == RUN.results
    assert loaded.metrics == ()


@pytest.mark.parametrize("document", MALFORMED_RUN_DOCUMENTS)
def test_load_result_rejects_malformed_documents(document: object, tmp_path: Path) -> None:
    path = write_document(document, tmp_path / "run.json")

    with pytest.raises(ValueError):
        load_result(path)
