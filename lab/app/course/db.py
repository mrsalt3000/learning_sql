"""Подключение курса к PostgreSQL: установка схем, проверка SQL, прогресс."""

from __future__ import annotations

import json
import threading
from collections import Counter
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import text

from .. import labdb
from .seed import seed_all

COURSE_VERSION = "2026-12-05.3"
SQL_DIR = Path(__file__).resolve().parent / "sql"
DOMAIN_SCHEMAS = ("ecommerce", "hr", "fintech", "logistics")

_INIT_LOCK = threading.Lock()
_INIT_STATE: dict[str, Any] = {"ready": False, "error": None, "version": None}


class CourseError(Exception):
    pass


def init_status() -> dict[str, Any]:
    return dict(_INIT_STATE)


def ensure_schema(force: bool = False) -> dict[str, Any]:
    """Создать учебные схемы, если версия данных не совпадает."""
    with _INIT_LOCK:
        try:
            with labdb.ddl_engine.connect() as conn:
                raw = conn.connection.driver_connection
                with raw.cursor() as cur:
                    cur.execute((SQL_DIR / "00_course.sql").read_text(encoding="utf-8"))
                    cur.execute("SELECT value FROM course.meta WHERE key = 'version'")
                    row = cur.fetchone()
                    current = row[0] if row else None
                    if current == COURSE_VERSION and not force:
                        cur.execute(
                            "SELECT to_regclass('ecommerce.orders') IS NOT NULL"
                        )
                        has_table = cur.fetchone()[0]
                        if has_table:
                            cur.execute("SELECT EXISTS (SELECT 1 FROM ecommerce.orders)")
                            if cur.fetchone()[0]:
                                _INIT_STATE.update(
                                    ready=True, error=None, version=current
                                )
                                return init_status()
                    for filename in (
                        "10_ecommerce.sql",
                        "20_hr.sql",
                        "30_fintech.sql",
                        "40_logistics.sql",
                    ):
                        cur.execute((SQL_DIR / filename).read_text(encoding="utf-8"))
            seed_all(labdb.engine)
            with labdb.ddl_engine.connect() as conn:
                raw = conn.connection.driver_connection
                with raw.cursor() as cur:
                    cur.execute(
                        "INSERT INTO course.meta (key, value) VALUES ('version', %s) "
                        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value",
                        (COURSE_VERSION,),
                    )
                    for schema in DOMAIN_SCHEMAS:
                        cur.execute(
                            "SELECT tablename FROM pg_tables WHERE schemaname = %s",
                            (schema,),
                        )
                        for (table,) in cur.fetchall():
                            cur.execute(f"ANALYZE {schema}.{table}")
            _INIT_STATE.update(ready=True, error=None, version=COURSE_VERSION)
        except Exception as exc:  # noqa: BLE001 - статус нужен порталу
            _INIT_STATE.update(ready=False, error=str(exc), version=None)
        return init_status()


def _canon(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, str, Decimal, date, datetime, time)):
        return value
    if isinstance(value, float):
        return round(value, 10)
    if isinstance(value, dict):
        return tuple(sorted((str(k), _canon(v)) for k, v in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_canon(item) for item in value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return bytes(value).hex()
    return str(value)


def run_query(sql: str, limit: int = 5000) -> dict[str, Any]:
    kind, statement = labdb.validate_free_sql(sql)
    if kind != "query":
        raise CourseError("В задании нужен SELECT или WITH, изменять данные нельзя.")
    with labdb.engine.connect() as conn:
        raw = conn.connection.driver_connection
        with raw.cursor() as cur:
            cur.execute("SET statement_timeout = '30s'")
            cur.execute("SET lock_timeout = '5s'")
            cur.execute("SET default_transaction_read_only = on")
            cur.execute(statement)
            description = cur.description or []
            columns = [column.name for column in description]
            types = [int(column.type_code) for column in description]
            rows = cur.fetchall()
    truncated = len(rows) > limit
    return {
        "columns": columns,
        "types": types,
        "rows": [tuple(_canon(cell) for cell in row) for row in rows[:limit]],
        "total_rows": len(rows),
        "truncated": truncated,
    }


def check_query(task: dict[str, Any], sql: str) -> dict[str, Any]:
    reference = task.get("solution_sql")
    if not reference:
        raise CourseError("Для этого задания нет автопроверки: используйте рубрику.")
    try:
        expected = run_query(reference)
        actual = run_query(sql)
    except CourseError:
        raise
    except Exception as exc:  # noqa: BLE001 - ошибки PostgreSQL показываем студенту
        raise CourseError(_friendly_pg_error(exc)) from exc

    issues: list[str] = []
    if len(actual["columns"]) != len(expected["columns"]):
        issues.append(
            f"Ожидается {len(expected['columns'])} столбцов, получено {len(actual['columns'])}."
        )
    else:
        for index, (want, got) in enumerate(zip(expected["columns"], actual["columns"]), 1):
            if want.lower() != got.lower():
                issues.append(f"Столбец {index}: ожидается «{want}», получен «{got}».")
        if expected["types"] != actual["types"]:
            issues.append("Типы столбцов отличаются от эталона.")

    if not issues:
        if task.get("order"):
            same = expected["rows"] == actual["rows"]
        else:
            same = Counter(expected["rows"]) == Counter(actual["rows"])
        if not same:
            issues.append(
                "Значения не совпали: "
                f"строк в эталоне {len(expected['rows'])}, у вас {len(actual['rows'])}."
            )
            diff = actual["rows"][:3]
            if diff:
                issues.append("Первые строки вашего результата: " + json.dumps(
                    diff, ensure_ascii=False, default=str
                )[:500])

    passed = not issues
    return {
        "passed": passed,
        "issues": issues,
        "columns": actual["columns"],
        "rows": actual["rows"][:50],
        "row_count": len(actual["rows"]),
        "expected_row_count": len(expected["rows"]),
        "truncated": actual["truncated"],
    }


def _friendly_pg_error(exc: Exception) -> str:
    message = str(getattr(exc, "orig", exc)).strip()
    lowered = message.lower()
    if "does not exist" in lowered:
        return "Объект не найден: " + message
    if "syntax error" in lowered:
        return "Синтаксическая ошибка: " + message
    if "read-only transaction" in lowered:
        return "В задании нельзя изменять данные: только SELECT/WITH."
    if "statement timeout" in lowered or "canceling statement" in lowered:
        return "Запрос выполнялся слишком долго (лимит 30 секунд)."
    return "PostgreSQL вернул ошибку: " + message


def solved_ids() -> set[str]:
    try:
        with labdb.engine.connect() as conn:
            rows = conn.execute(text("SELECT task_id FROM course.progress")).fetchall()
        return {row[0] for row in rows}
    except Exception:  # noqa: BLE001 - портал должен открываться и без схемы
        return set()


def set_solved(task_id: str, solved: bool) -> None:
    with labdb.engine.begin() as conn:
        if solved:
            conn.execute(
                text(
                    "INSERT INTO course.progress (task_id) VALUES (:task_id) "
                    "ON CONFLICT (task_id) DO NOTHING"
                ),
                {"task_id": task_id},
            )
        else:
            conn.execute(
                text("DELETE FROM course.progress WHERE task_id = :task_id"),
                {"task_id": task_id},
            )


def schema_counts() -> dict[str, dict[str, int]]:
    try:
        with labdb.engine.connect() as conn:
            rows = conn.execute(text(
                """
                SELECT n.nspname, c.relname, GREATEST(c.reltuples, 0)::bigint
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE n.nspname = ANY(:schemas) AND c.relkind = 'r'
                ORDER BY n.nspname, c.relname
                """
            ), {"schemas": list(DOMAIN_SCHEMAS)}).fetchall()
        result: dict[str, dict[str, int]] = {schema: {} for schema in DOMAIN_SCHEMAS}
        for schema, table, count in rows:
            result.setdefault(schema, {})[table] = int(count or 0)
        return result
    except Exception:  # noqa: BLE001
        return {schema: {} for schema in DOMAIN_SCHEMAS}


def schema_details(schema: str) -> dict[str, Any]:
    """Столбцы, ключи и внешние связи одной учебной схемы."""
    if schema not in DOMAIN_SCHEMAS:
        raise CourseError("Неизвестная схема курса.")
    with labdb.engine.connect() as conn:
        columns = conn.execute(text(
            """
            SELECT table_name, column_name, data_type, is_nullable, ordinal_position
            FROM information_schema.columns
            WHERE table_schema = :schema
            ORDER BY table_name, ordinal_position
            """
        ), {"schema": schema}).fetchall()
        primary = conn.execute(text(
            """
            SELECT tc.table_name, kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON kcu.constraint_name = tc.constraint_name
             AND kcu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY' AND tc.table_schema = :schema
            ORDER BY tc.table_name, kcu.ordinal_position
            """
        ), {"schema": schema}).fetchall()
        foreign = conn.execute(text(
            """
            SELECT tc.table_name, kcu.column_name,
                   ccu.table_name AS ref_table, ccu.column_name AS ref_column
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON kcu.constraint_name = tc.constraint_name
             AND kcu.table_schema = tc.table_schema
            JOIN information_schema.constraint_column_usage ccu
              ON ccu.constraint_name = tc.constraint_name
             AND ccu.table_schema = tc.table_schema
            WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema = :schema
            ORDER BY tc.table_name, kcu.ordinal_position
            """
        ), {"schema": schema}).fetchall()
        counts = conn.execute(text(
            """
            SELECT c.relname, GREATEST(c.reltuples, 0)::bigint
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = :schema AND c.relkind = 'r'
            """
        ), {"schema": schema}).fetchall()

    tables: dict[str, dict[str, Any]] = {}
    for table, column, data_type, nullable, _position in columns:
        tables.setdefault(table, {"name": table, "columns": [], "primary": [], "foreign": []})
        tables[table]["columns"].append({
            "name": column,
            "type": data_type,
            "nullable": nullable == "YES",
        })
    for table, column in primary:
        tables.setdefault(table, {"name": table, "columns": [], "primary": [], "foreign": []})
        tables[table]["primary"].append(column)
    for table, column, ref_table, ref_column in foreign:
        tables.setdefault(table, {"name": table, "columns": [], "primary": [], "foreign": []})
        tables[table]["foreign"].append({
            "column": column,
            "ref_table": ref_table,
            "ref_column": ref_column,
        })
    row_counts = {table: int(count or 0) for table, count in counts}
    for table in tables.values():
        table["rows"] = row_counts.get(table["name"], 0)
    return {"name": schema, "tables": list(tables.values())}
