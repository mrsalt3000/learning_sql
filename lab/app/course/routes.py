"""HTTP-маршруты учебного портала."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from . import db as course_db
from . import tasks as task_bank
from . import theory as theory_pages
from .content import (
    HOVER_TERMS,
    LEVELS,
    LEVEL_LABELS,
    MODULES,
    MODULE_BY_N,
    SCHEMAS,
    SCHEMA_BY_NAME,
    TYPE_LABELS,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.globals.update(
    LEVELS=LEVELS,
    MODULES=MODULES,
    LEVEL_LABELS=LEVEL_LABELS,
    TYPE_LABELS=TYPE_LABELS,
    SCHEMAS=SCHEMAS,
    HOVER_TERMS=HOVER_TERMS,
    stats=task_bank.stats(),
)

router = APIRouter()


class CheckBody(BaseModel):
    sql: str


class SolveBody(BaseModel):
    solved: bool


def _solved() -> set[str]:
    return course_db.solved_ids()


def _level_progress(solved: set[str]) -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for level in LEVELS:
        items = task_bank.TASKS_BY_LEVEL[level["id"]]
        done = sum(1 for task in items if task["id"] in solved)
        result[level["id"]] = {"done": done, "total": len(items)}
    return result


def _module_progress(solved: set[str]) -> dict[int, dict[str, int]]:
    result: dict[int, dict[str, int]] = {}
    for module in MODULES:
        items = task_bank.TASKS_BY_MODULE[module["n"]]
        done = sum(1 for task in items if task["id"] in solved)
        result[module["n"]] = {"done": done, "total": len(items)}
    return result


def _back_url(value: str | None, fallback: str) -> str:
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return fallback


@router.get("/", response_class=HTMLResponse)
def portal_index(request: Request):
    solved = _solved()
    progress = _level_progress(solved)
    total_done = sum(item["done"] for item in progress.values())
    return templates.TemplateResponse(request, "course/index.html", {
        "active": "index",
        "progress": progress,
        "module_progress": _module_progress(solved),
        "total_done": total_done,
        "db_status": course_db.init_status(),
    })


@router.get("/theory", response_class=HTMLResponse)
def theory_index(request: Request):
    pages = [page for page in theory_pages.THEORY_PAGES]
    return templates.TemplateResponse(request, "course/theory_index.html", {
        "active": "theory",
        "pages": pages,
        "glossary": theory_pages.glossary_page(),
        "antipatterns": theory_pages.antipatterns_page(),
    })


@router.get("/theory/{slug}", response_class=HTMLResponse)
def theory_page(request: Request, slug: str, from_: str | None = None):
    back = _back_url(from_ or request.query_params.get("from"), "/theory")
    if slug == "glossary":
        page = theory_pages.glossary_page()
    elif slug == "antipatterns":
        page = theory_pages.antipatterns_page()
    else:
        page = theory_pages.THEORY_BY_SLUG.get(slug)
    if page is None:
        raise HTTPException(404, "Страница теории не найдена")
    related = [task for task in task_bank.TASKS if task["module_slug"] == slug]
    module = MODULE_BY_N.get(page.get("module", 0))
    return templates.TemplateResponse(request, "course/theory_page.html", {
        "active": "theory",
        "page": page,
        "module": module,
        "related": related,
        "back_url": back,
        "back_label": "← назад" if back != "/theory" else "← все разделы теории",
    })


@router.get("/tasks", response_class=HTMLResponse)
def tasks_index(request: Request, level: str | None = None, type: str | None = None,
                module: int | None = None):
    items = task_bank.TASKS
    if level in LEVEL_LABELS:
        items = [task for task in items if task["level"] == level]
    if type in TYPE_LABELS:
        items = [task for task in items if task["type"] == type]
    if module in MODULE_BY_N:
        items = [task for task in items if task["module"] == module]
    solved = _solved()
    return templates.TemplateResponse(request, "course/tasks.html", {
        "active": "tasks",
        "tasks": items,
        "solved": solved,
        "filter_level": level,
        "filter_type": type,
        "filter_module": module,
        "level_progress": _level_progress(solved),
    })


@router.get("/tasks/{task_id}", response_class=HTMLResponse)
def task_page(request: Request, task_id: str):
    task = task_bank.get_task(task_id)
    if task is None:
        raise HTTPException(404, "Задание не найдено")
    theory = task_bank.module_theory(task)
    solved = task_id in _solved()
    return templates.TemplateResponse(request, "course/task.html", {
        "active": "tasks",
        "task": task,
        "theory": theory,
        "solved": solved,
    })


@router.get("/schemas", response_class=HTMLResponse)
def schemas_index(request: Request):
    counts = course_db.schema_counts()
    details = []
    for schema in SCHEMAS:
        table_counts = counts.get(schema["name"], {})
        details.append({
            **schema,
            "table_count": len(schema["tables"]),
            "rows": sum(table_counts.values()),
            "counts": table_counts,
        })
    return templates.TemplateResponse(request, "course/schemas.html", {
        "active": "schemas",
        "schemas": details,
        "db_status": course_db.init_status(),
    })


@router.get("/schemas/{name}", response_class=HTMLResponse)
def schema_page(request: Request, name: str):
    schema = SCHEMA_BY_NAME.get(name)
    if schema is None:
        raise HTTPException(404, "Схема не найдена")
    try:
        details = course_db.schema_details(name)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(503, f"Схема ещё не готова: {exc}") from exc
    purposes = schema.get("tables", {})
    for table in details["tables"]:
        table["purpose"] = purposes.get(table["name"], "")
    details["tables"].sort(key=lambda table: table["name"])
    return templates.TemplateResponse(request, "course/schema_page.html", {
        "active": "schemas",
        "schema": schema,
        "details": details,
    })


@router.get("/solutions", response_class=HTMLResponse)
def solutions_index(request: Request):
    by_module = []
    for module in MODULES:
        by_module.append((module, task_bank.TASKS_BY_MODULE[module["n"]]))
    return templates.TemplateResponse(request, "course/solutions.html", {
        "active": "solutions",
        "by_module": by_module,
    })


@router.get("/api/course/health")
def course_health():
    errors = task_bank.validate()
    return {
        "db": course_db.init_status(),
        "tasks": len(task_bank.TASKS),
        "errors": errors,
    }


@router.get("/api/course/tasks/{task_id}/solution")
def course_solution(task_id: str):
    task = task_bank.get_task(task_id)
    if task is None:
        raise HTTPException(404, "Задание не найдено")
    return {
        "id": task["id"],
        "mode": task["mode"],
        "sql": task["solution_sql"],
        "note": task["solution_note"],
        "rubric": task["rubric"],
    }


@router.post("/api/course/tasks/{task_id}/check")
def course_check(task_id: str, body: CheckBody):
    task = task_bank.get_task(task_id)
    if task is None:
        raise HTTPException(404, "Задание не найдено")
    if task["mode"] != "sql":
        raise HTTPException(400, "У этой задачи нет автопроверки: используйте рубрику.")
    try:
        result = course_db.check_query(task, body.sql)
    except course_db.CourseError as exc:
        raise HTTPException(400, str(exc)) from exc
    if result["passed"]:
        course_db.set_solved(task_id, True)
    return result


@router.post("/api/course/tasks/{task_id}/solve")
def course_solve(task_id: str, body: SolveBody):
    if task_bank.get_task(task_id) is None:
        raise HTTPException(404, "Задание не найдено")
    course_db.set_solved(task_id, body.solved)
    return {"solved": body.solved}
