"""Общий формат банка задач и служебные функции."""

from __future__ import annotations

from typing import Any

from .content import MODULE_BY_N, TYPE_LABELS


def task(
    task_id: str,
    module: int,
    type_: str,
    title: str,
    summary: str,
    theory: str,
    condition: str,
    tables: list[str],
    hints: list[str],
    solution_sql: str,
    solution_note: str,
    *,
    order: bool = False,
    mode: str | None = None,
    rubric: list[str] | None = None,
    concepts: list[str] | None = None,
    difficulty: int = 1,
) -> dict[str, Any]:
    module_meta = MODULE_BY_N[module]
    resolved_mode = mode or ("sql" if type_ == "query" else "manual")
    return {
        "id": task_id,
        "module": module,
        "module_slug": module_meta["slug"],
        "module_title": module_meta["title"],
        "level": module_meta["level"],
        "type": type_,
        "type_label": TYPE_LABELS[type_],
        "title": title,
        "summary": summary,
        "theory": theory,
        "condition": condition,
        "tables": tables,
        "hints": hints,
        "solution_sql": solution_sql.strip(),
        "solution_note": solution_note,
        "order": order,
        "mode": resolved_mode,
        "rubric": rubric or [],
        "concepts": concepts or [],
        "difficulty": difficulty,
    }


def public_task(item: dict[str, Any]) -> dict[str, Any]:
    hidden = {"solution_sql", "solution_note"}
    return {key: value for key, value in item.items() if key not in hidden}


def sql_task(*args, **kwargs) -> dict[str, Any]:
    kwargs.setdefault("mode", "sql")
    return task(*args, **kwargs)


def manual_task(*args, **kwargs) -> dict[str, Any]:
    kwargs.setdefault("mode", "manual")
    return task(*args, **kwargs)
