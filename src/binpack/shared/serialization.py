"""JSON persistence for instances and experiment runs."""

import json
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import cast

from binpack.model import Container, Instance, Node
from binpack.results import AlgorithmResult, ExperimentRun, QualityMetrics
from binpack.solution import Assignment, Solution


def dump_instance(instance: Instance, path: Path) -> None:
    """Write the instance to ``path`` as a JSON document."""
    _write_document(asdict(instance), path)


def load_instance(path: Path) -> Instance:
    """Read an instance from the JSON document at ``path``."""
    return _instance_from_document(_read_document(path), "instance")


def dump_result(run: ExperimentRun, path: Path) -> None:
    """Write the experiment run to ``path`` as a JSON document."""
    _write_document(asdict(run), path)


def load_result(path: Path) -> ExperimentRun:
    """Read an experiment run from the JSON document at ``path``."""
    return _run_from_document(_read_document(path), "run")


def _write_document(document: object, path: Path) -> None:
    """Write a JSON document to the path, creating missing parents."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")


def _read_document(path: Path) -> object:
    """Return the parsed JSON document at the path."""
    return json.loads(path.read_text(encoding="utf-8"))


def _mapping(value: object, where: str) -> dict[str, object]:
    """Return the value as a JSON object, or reject it."""
    if not isinstance(value, dict):
        raise ValueError(f"{where} must be a JSON object")
    return cast("dict[str, object]", value)


def _field(document: dict[str, object], key: str, where: str) -> object:
    """Return one required key of the document, or reject its absence."""
    if key not in document:
        raise ValueError(f"{where} is missing the {key!r} key")
    return document[key]


def _text(value: object, where: str) -> str:
    """Return a string value, or reject it."""
    if not isinstance(value, str):
        raise ValueError(f"{where} must be a string")
    return value


def _string(document: dict[str, object], key: str, where: str) -> str:
    """Return a required string field."""
    return _text(_field(document, key, where), f"{where}.{key}")


def _array(document: dict[str, object], key: str, where: str) -> list[object]:
    """Return a required array field."""
    value = _field(document, key, where)
    if not isinstance(value, list):
        raise ValueError(f"{where}.{key} must be an array")
    return value


def _integer(document: dict[str, object], key: str, where: str) -> int:
    """Return a required integer field, rejecting a JSON boolean."""
    value = _field(document, key, where)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{where}.{key} must be an integer")
    return value


def _number(document: dict[str, object], key: str, where: str) -> float:
    """Return a required number field coerced to float, rejecting a JSON boolean."""
    value = _field(document, key, where)
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise ValueError(f"{where}.{key} must be a number")
    return float(value)


def _items[T](
    document: dict[str, object],
    key: str,
    where: str,
    read: Callable[[object, str], T],
) -> tuple[T, ...]:
    """Return a required array field parsed item by item."""
    return tuple(
        read(item, f"{where}.{key}[{index}]")
        for index, item in enumerate(_array(document, key, where))
    )


def _instance_from_document(value: object, where: str) -> Instance:
    """Build an instance from its JSON object."""
    document = _mapping(value, where)
    return Instance(
        name=_string(document, "name", where),
        nodes=_items(document, "nodes", where, _node_from_document),
        containers=_items(document, "containers", where, _container_from_document),
    )


def _node_from_document(value: object, where: str) -> Node:
    """Build a node from its JSON object."""
    document = _mapping(value, where)
    return Node(
        id=_string(document, "id", where),
        cpu_capacity=_number(document, "cpu_capacity", where),
        ram_capacity=_number(document, "ram_capacity", where),
    )


def _container_from_document(value: object, where: str) -> Container:
    """Build a container from its JSON object."""
    document = _mapping(value, where)
    return Container(
        id=_string(document, "id", where),
        cpu=_number(document, "cpu", where),
        ram=_number(document, "ram", where),
        priority=_integer(document, "priority", where),
    )


def _solution_from_document(value: object, where: str) -> Solution:
    """Build a solution from its JSON object."""
    document = _mapping(value, where)
    return Solution(
        assignments=_items(document, "assignments", where, _assignment_from_document),
        unassigned=_items(document, "unassigned", where, _text),
    )


def _assignment_from_document(value: object, where: str) -> Assignment:
    """Build an assignment from its JSON object."""
    document = _mapping(value, where)
    return Assignment(
        node_id=_string(document, "node_id", where),
        container_ids=_items(document, "container_ids", where, _text),
    )


def _result_from_document(value: object, where: str) -> AlgorithmResult:
    """Build an algorithm result from its JSON object."""
    document = _mapping(value, where)
    solution = _field(document, "solution", where)
    return AlgorithmResult(
        algorithm=_string(document, "algorithm", where),
        solution=_solution_from_document(solution, f"{where}.solution"),
        seed=_integer(document, "seed", where),
        runtime_seconds=_number(document, "runtime_seconds", where),
    )


def _metrics_from_document(value: object, where: str) -> QualityMetrics:
    """Build quality metrics from their JSON object."""
    document = _mapping(value, where)
    return QualityMetrics(
        launched=_integer(document, "launched", where),
        priority_sum=_integer(document, "priority_sum", where),
        served_fraction=_number(document, "served_fraction", where),
        cpu_utilization=_number(document, "cpu_utilization", where),
        ram_utilization=_number(document, "ram_utilization", where),
        objective_value=_number(document, "objective_value", where),
        runtime_seconds=_number(document, "runtime_seconds", where),
    )


def _run_from_document(value: object, where: str) -> ExperimentRun:
    """Build an experiment run from its JSON object."""
    document = _mapping(value, where)
    instance = _field(document, "instance", where)
    return ExperimentRun(
        instance=_instance_from_document(instance, f"{where}.instance"),
        results=_items(document, "results", where, _result_from_document),
        metrics=_items(document, "metrics", where, _metrics_from_document),
    )
