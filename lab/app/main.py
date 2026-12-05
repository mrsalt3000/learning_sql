from __future__ import annotations

import threading
from pathlib import Path

import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from . import labdb
from .checks import evaluate
from .course import db as course_db
from .course import tasks as course_tasks
from .course.routes import router as course_router
from .tasks import SOLUTIONS, get_task, public_tasks

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

DB_ERRORS = (SQLAlchemyError, psycopg.Error)

app = FastAPI(title="SQL Course Lab")
app.include_router(course_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

CHECK_LOCK = threading.Lock()


@app.on_event("startup")
def init_course() -> None:
    """Создать схемы курса при первом запуске, не роняя портал при ошибке."""
    course_db.ensure_schema()
    course_tasks.validate()


class CheckRequest(BaseModel):
    sql: str | None = None
    choice: int | None = None


class SandboxRequest(BaseModel):
    sql: str


class CompareRequest(BaseModel):
    sql_a: str
    sql_b: str
    index_sql: str | None = None


def _ensure_not_reloading() -> None:
    if labdb.reload_status().get("running"):
        raise HTTPException(409, "База перезаливается. Дождитесь завершения.")


def _human_error(exc: Exception) -> str:
    message = str(getattr(exc, "orig", exc)).strip()
    lowered = message.lower()
    if "already exists" in lowered:
        return "Индекс с таким именем уже существует. Задайте другое имя или нажмите «Сбросить индексы»."
    if "syntax error" in lowered:
        return "Синтаксическая ошибка в SQL: " + message
    if "read-only transaction" in lowered:
        return "В свободном режиме нельзя изменять данные: SELECT/WITH выполняется в read-only транзакции."
    if "does not exist" in lowered:
        return "Объект не найден: " + message
    return "PostgreSQL вернул ошибку: " + message


@app.get("/lab")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def api_health():
    try:
        return labdb.health()
    except Exception as exc:  # noqa: BLE001 - статус должен быть виден во фронтенде
        return {"ok": False, "error": str(exc)}


@app.get("/api/tasks")
def api_tasks():
    return {"tasks": public_tasks()}


@app.get("/api/schema")
def api_schema():
    try:
        return labdb.schema_snapshot()
    except DB_ERRORS as exc:
        raise HTTPException(503, _human_error(exc)) from exc


@app.post("/api/sandbox")
def api_sandbox(body: SandboxRequest):
    _ensure_not_reloading()
    try:
        with CHECK_LOCK:
            kind, statement = labdb.validate_free_sql(body.sql)
            if kind == "ddl":
                created = labdb.run_ddl(statement)
                catalog = labdb.index_catalog([created])
                return {
                    "kind": "ddl",
                    "message": "Индекс создан",
                    "created_index": created,
                    "index": catalog[0] if catalog else None,
                }
            return labdb.run_sandbox_query(statement)
    except labdb.LabError as exc:
        raise HTTPException(400, str(exc)) from exc
    except DB_ERRORS as exc:
        raise HTTPException(400, _human_error(exc)) from exc


@app.post("/api/sandbox/compare")
def api_sandbox_compare(body: CompareRequest):
    _ensure_not_reloading()
    try:
        with CHECK_LOCK:
            return labdb.compare_queries(body.sql_a, body.sql_b, body.index_sql)
    except labdb.LabError as exc:
        raise HTTPException(400, str(exc)) from exc
    except DB_ERRORS as exc:
        raise HTTPException(400, _human_error(exc)) from exc


@app.post("/api/reset-database")
def api_reset_database():
    try:
        return labdb.start_database_reload()
    except labdb.LabError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.get("/api/reset-database/status")
def api_reset_database_status():
    return labdb.reload_status()


@app.get("/api/tasks/{task_id}/solution")
def api_solution(task_id: str):
    task = get_task(task_id)
    if task is None:
        raise HTTPException(404, "Задание не найдено")

    if task["kind"] == "quiz":
        correct_index = next(
            (index for index, option in enumerate(task["options"]) if option["correct"]),
            None,
        )
        return {
            "kind": "quiz",
            "correct_index": correct_index,
            "correct_option": task["options"][correct_index]["text"],
            "note": task["explanation"],
        }

    entry = SOLUTIONS.get(task_id)
    if entry is None:
        raise HTTPException(404, "Для этого задания решение не задано")
    return {"kind": "index", "solution": entry["sql"], "note": entry["note"]}


@app.post("/api/tasks/{task_id}/check")
def api_check(task_id: str, body: CheckRequest):
    _ensure_not_reloading()
    task = get_task(task_id)
    if task is None:
        raise HTTPException(404, "Задание не найдено")

    if task["kind"] == "quiz":
        if body.choice is None:
            raise HTTPException(400, "Выберите вариант ответа")
        if not 0 <= body.choice < len(task["options"]):
            raise HTTPException(400, "Некорректный вариант ответа")
        correct = next(
            (index for index, option in enumerate(task["options"]) if option["correct"]),
            None,
        )
        passed = body.choice == correct
        return {
            "status": "passed" if passed else "failed",
            "checks": [
                {
                    "label": "Выбран правильный вариант",
                    "ok": passed,
                    "detail": "Верно" if passed else "Ответ не совпал с объяснением планировщика",
                }
            ],
            "explanation": task["explanation"],
            "correct_index": correct,
            "metrics": None,
            "plan": None,
        }

    if not body.sql or not body.sql.strip():
        raise HTTPException(400, "Напишите CREATE INDEX в редакторе")

    try:
        with CHECK_LOCK:
            statement = labdb.validate_ddl(body.sql)
            created = labdb.run_ddl(statement)
            settings = task.get("checks", {}).get("planner_settings")
            doc = labdb.explain_query(task["reference"], settings)
            catalog = labdb.index_catalog()
        result = evaluate(task, doc, catalog)
        result["query"] = task["reference"]
        result["created_index"] = created
        if settings:
            result["planner_settings"] = settings
        return result
    except labdb.LabError as exc:
        raise HTTPException(400, str(exc)) from exc
    except DB_ERRORS as exc:
        raise HTTPException(400, _human_error(exc)) from exc


@app.post("/api/reset-indexes")
def api_reset_indexes():
    _ensure_not_reloading()
    try:
        dropped = labdb.reset_student_indexes()
        return {"dropped": dropped, "count": len(dropped)}
    except DB_ERRORS as exc:
        raise HTTPException(400, _human_error(exc)) from exc
