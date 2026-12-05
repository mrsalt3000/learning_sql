"""Единый банк задач курса и проверка покрытия."""

from __future__ import annotations

from collections import Counter
from typing import Any

from .content import LEVELS, MODULES, MODULE_BY_N
from .tasks_common import public_task
from .tasks_expert import TASKS as EXPERT
from .tasks_junior import TASKS as JUNIOR
from .tasks_middle import TASKS as MIDDLE
from .tasks_senior import TASKS as SENIOR
from .theory import THEORY_BY_SLUG

TASKS: list[dict[str, Any]] = [*JUNIOR, *MIDDLE, *SENIOR, *EXPERT]
TASK_BY_ID = {task["id"]: task for task in TASKS}
TASKS_BY_LEVEL: dict[str, list[dict[str, Any]]] = {
    level["id"]: [task for task in TASKS if task["level"] == level["id"]]
    for level in LEVELS
}
TASKS_BY_MODULE: dict[int, list[dict[str, Any]]] = {
    module["n"]: [task for task in TASKS if task["module"] == module["n"]]
    for module in MODULES
}
LEVEL_COUNTS = {level["id"]: len(items) for level, items in
                ((level, TASKS_BY_LEVEL[level["id"]]) for level in LEVELS)}
TYPE_COUNTS = Counter(task["type"] for task in TASKS)


def get_task(task_id: str) -> dict[str, Any] | None:
    return TASK_BY_ID.get(task_id)


def public_tasks() -> list[dict[str, Any]]:
    return [public_task(task) for task in TASKS]


def public_task_list(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [public_task(task) for task in items]


def module_theory(task: dict[str, Any]) -> dict[str, Any] | None:
    return THEORY_BY_SLUG.get(task["module_slug"])


def validate() -> list[str]:
    issues: list[str] = []
    ids = Counter(task["id"] for task in TASKS)
    duplicates = [task_id for task_id, count in ids.items() if count > 1]
    if duplicates:
        issues.append("Повторяющиеся id: " + ", ".join(sorted(duplicates)))
    if len(TASKS) != 120:
        issues.append(f"Ожидается 120 задач, найдено {len(TASKS)}.")

    for task in TASKS:
        module = MODULE_BY_N.get(task["module"])
        if module is None:
            issues.append(f"{task['id']}: неизвестный модуль {task['module']}.")
            continue
        if task["level"] != module["level"]:
            issues.append(f"{task['id']}: уровень не совпадает с модулем.")
        if task["module_slug"] not in THEORY_BY_SLUG:
            issues.append(f"{task['id']}: нет страницы теории {task['module_slug']}.")
        if not task["theory"].strip():
            issues.append(f"{task['id']}: пустой блок теории.")
        if not task["solution_sql"].strip():
            issues.append(f"{task['id']}: нет эталонного SQL.")
        if task["mode"] == "manual" and not task["rubric"]:
            issues.append(f"{task['id']}: ручная задача без рубрики.")
        if task["type"] == "query" and task["mode"] != "sql":
            issues.append(f"{task['id']}: SQL-задача без автопроверки.")

    for module in MODULES:
        items = TASKS_BY_MODULE[module["n"]]
        counts = Counter(task["type"] for task in items)
        expected = module["counts"]
        for type_ in ("query", "design", "performance"):
            if counts.get(type_, 0) != expected[type_]:
                issues.append(
                    f"Модуль {module['n']}: {type_} ожидается {expected[type_]}, "
                    f"найдено {counts.get(type_, 0)}."
                )
    return issues


def stats() -> dict[str, Any]:
    return {
        "total": len(TASKS),
        "levels": LEVEL_COUNTS,
        "types": dict(TYPE_COUNTS),
        "modules": len(MODULES),
        "schemas": 4,
    }
