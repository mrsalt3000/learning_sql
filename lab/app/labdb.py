from __future__ import annotations

import json
import os
import re
import threading
import time
import traceback
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://shop:shop@localhost:5433/shop"
)
DB_INIT_DIR = Path(os.environ.get("DB_INIT_DIR", "/app/db-init"))

engine = create_engine(DATABASE_URL, poolclass=NullPool, future=True)
ddl_engine = create_engine(
    DATABASE_URL, poolclass=NullPool, future=True, isolation_level="AUTOCOMMIT"
)
sandbox_engine = create_engine(
    DATABASE_URL, poolclass=NullPool, future=True, isolation_level="AUTOCOMMIT"
)

ALLOWED_DDL = re.compile(r"^\s*create\s+(unique\s+)?index\b", re.IGNORECASE)

ALLOWED_PLANNER_SETTINGS = {
    "random_page_cost",
    "seq_page_cost",
    "enable_seqscan",
    "enable_bitmapscan",
    "enable_indexscan",
    "work_mem",
}

INDEX_CATALOG_SQL = """
SELECT c.relname AS index_name,
       t.relname AS table_name,
       am.amname AS method,
       i.indpred IS NOT NULL AS is_partial,
       pg_get_indexdef(i.indexrelid) AS definition,
       pg_size_pretty(pg_relation_size(i.indexrelid)) AS size,
       (SELECT array_agg(a.attname ORDER BY k.ord)
          FROM unnest(i.indkey::int2[]) WITH ORDINALITY AS k(attnum, ord)
          LEFT JOIN pg_attribute a
                 ON a.attrelid = i.indrelid AND a.attnum = k.attnum
         WHERE k.ord <= i.indnkeyatts) AS key_columns
FROM pg_index i
JOIN pg_class c ON c.oid = i.indexrelid
JOIN pg_class t ON t.oid = i.indrelid
JOIN pg_namespace n ON n.oid = t.relnamespace
JOIN pg_am am ON am.oid = c.relam
WHERE n.nspname = 'public' AND i.indisvalid
ORDER BY t.relname, c.relname
"""


class LabError(Exception):
    pass


DOLLAR_QUOTE = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*\$|\$\$")


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def strip_sql_comments(sql: str) -> str:
    """Убрать -- и /* */ комментарии, не трогая строковые литералы."""
    result: list[str] = []
    i = 0
    n = len(sql)
    state = "normal"
    dollar_tag = ""
    while i < n:
        char = sql[i]
        nxt = sql[i + 1] if i + 1 < n else ""
        if state == "normal":
            if char == "-" and nxt == "-":
                i += 2
                while i < n and sql[i] not in "\r\n":
                    i += 1
                result.append(" ")
                continue
            if char == "/" and nxt == "*":
                i += 2
                depth = 1
                while i < n and depth:
                    if sql[i] == "/" and i + 1 < n and sql[i + 1] == "*":
                        depth += 1
                        i += 2
                    elif sql[i] == "*" and i + 1 < n and sql[i + 1] == "/":
                        depth -= 1
                        i += 2
                    else:
                        i += 1
                result.append(" ")
                continue
            if char == "'":
                state = "single"
                result.append(char)
                i += 1
                continue
            if char == '"':
                state = "double"
                result.append(char)
                i += 1
                continue
            if char == "$":
                match = DOLLAR_QUOTE.match(sql, i)
                if match:
                    dollar_tag = match.group(0)
                    state = "dollar"
                    result.append(dollar_tag)
                    i += len(dollar_tag)
                    continue
            result.append(char)
            i += 1
            continue

        if state == "single":
            result.append(char)
            if char == "'":
                if nxt == "'":
                    result.append(nxt)
                    i += 2
                    continue
                state = "normal"
            i += 1
            continue

        if state == "double":
            result.append(char)
            if char == '"':
                if nxt == '"':
                    result.append(nxt)
                    i += 2
                    continue
                state = "normal"
            i += 1
            continue

        # dollar-quoted string
        if sql.startswith(dollar_tag, i):
            result.append(dollar_tag)
            i += len(dollar_tag)
            state = "normal"
            continue
        result.append(char)
        i += 1

    return "".join(result)


def split_sql_statements(sql: str) -> list[str]:
    """Разбить SQL на выражения, игнорируя ; внутри строк и комментариев."""
    cleaned = strip_sql_comments(sql)
    statements: list[str] = []
    buffer: list[str] = []
    state = "normal"
    dollar_tag = ""
    i = 0
    n = len(cleaned)
    while i < n:
        char = cleaned[i]
        if state == "normal":
            if char == "'":
                state = "single"
                buffer.append(char)
                i += 1
            elif char == '"':
                state = "double"
                buffer.append(char)
                i += 1
            elif char == "$":
                match = DOLLAR_QUOTE.match(cleaned, i)
                if match:
                    dollar_tag = match.group(0)
                    state = "dollar"
                    buffer.append(dollar_tag)
                    i += len(dollar_tag)
                else:
                    buffer.append(char)
                    i += 1
            elif char == ";":
                statement = "".join(buffer).strip()
                if statement:
                    statements.append(statement)
                buffer = []
                i += 1
            else:
                buffer.append(char)
                i += 1
            continue

        if state == "single":
            buffer.append(char)
            if char == "'":
                if i + 1 < n and cleaned[i + 1] == "'":
                    buffer.append("'")
                    i += 2
                    continue
                state = "normal"
            i += 1
            continue

        if state == "double":
            buffer.append(char)
            if char == '"':
                if i + 1 < n and cleaned[i + 1] == '"':
                    buffer.append('"')
                    i += 2
                    continue
                state = "normal"
            i += 1
            continue

        if cleaned.startswith(dollar_tag, i):
            buffer.append(dollar_tag)
            i += len(dollar_tag)
            state = "normal"
            continue
        buffer.append(char)
        i += 1

    statement = "".join(buffer).strip()
    if statement:
        statements.append(statement)
    return statements


def validate_ddl(sql: str) -> str:
    statements = split_sql_statements(sql)
    if not statements:
        raise LabError("Нет SQL: комментарии не считаются запросом.")
    if len(statements) != 1:
        raise LabError("Нужно ровно одно SQL-выражение: один CREATE INDEX.")
    statement = statements[0]
    if not ALLOWED_DDL.match(statement):
        raise LabError("В этом задании можно выполнить только CREATE INDEX.")
    if re.search(r"\bon\s+(?:[a-z_][a-z0-9_]*\.)?pg_", statement, re.IGNORECASE):
        raise LabError("Системные таблицы PostgreSQL трогать нельзя.")
    if re.search(r"\bon\s+(?:information_schema|pg_catalog)\.", statement, re.IGNORECASE):
        raise LabError("Системные таблицы PostgreSQL трогать нельзя.")
    return statement


def validate_free_sql(sql: str) -> tuple[str, str]:
    statements = split_sql_statements(sql)
    if not statements:
        raise LabError("Введите SQL: комментарии не считаются запросом.")
    if len(statements) != 1:
        raise LabError("Выполняйте по одному выражению за раз.")
    statement = statements[0]
    if ALLOWED_DDL.match(statement):
        return "ddl", validate_ddl(sql)
    if re.match(r"^(select|with)\b", statement, re.IGNORECASE):
        return "query", statement
    raise LabError("В свободном режиме доступны только SELECT/WITH и CREATE INDEX.")


def run_ddl(statement: str) -> str:
    with ddl_engine.connect() as conn:
        with conn.connection.cursor() as cur:
            cur.execute("SET statement_timeout = '180s'")
            cur.execute("SET lock_timeout = '10s'")
            cur.execute(statement)
            cur.execute(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = 'public' AND c.relkind = 'i' "
                "ORDER BY c.oid DESC LIMIT 1"
            )
            created = cur.fetchone()[0]
    return str(created) if created else statement


def explain_query(sql: str, settings: dict[str, str] | None = None) -> dict[str, Any]:
    statement = sql.strip().rstrip(";")
    with engine.connect() as conn:
        # Прямой DBAPI-курсор без params: psycopg не пытается трактовать
        # символы % в ILIKE как placeholder.
        with conn.connection.cursor() as cur:
            cur.execute("SET statement_timeout = '90s'")
            cur.execute("SET lock_timeout = '10s'")
            for key, value in (settings or {}).items():
                if key not in ALLOWED_PLANNER_SETTINGS or not re.fullmatch(
                    r"[A-Za-z0-9_.]+", str(value)
                ):
                    raise LabError("Недопустимая настройка планировщика")
                cur.execute(f"SET {key} = {value}")
            cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + statement)
            raw = cur.fetchone()[0]
    data = raw if isinstance(raw, (dict, list)) else json.loads(raw)
    doc = data[0] if isinstance(data, list) else data
    return doc


def _json_safe(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return str(value)


def run_sandbox_query(statement: str, limit: int = 500) -> dict[str, Any]:
    wrapped = f"SELECT * FROM ({statement}) AS sandbox_q LIMIT {int(limit) + 1}"
    with sandbox_engine.connect() as conn:
        with conn.connection.cursor() as cur:
            cur.execute("SET statement_timeout = '30s'")
            cur.execute("SET lock_timeout = '5s'")
            # Защита от DML внутри WITH и любых записей.
            cur.execute("SET default_transaction_read_only = on")
            cur.execute(wrapped)
            columns = [description.name for description in (cur.description or [])]
            rows = cur.fetchall()
            truncated = len(rows) > limit
            rows = rows[:limit]
            cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + statement)
            raw = cur.fetchone()[0]
    data = raw if isinstance(raw, (dict, list)) else json.loads(raw)
    doc = data[0] if isinstance(data, list) else data
    root = doc.get("Plan", {})
    return {
        "kind": "query",
        "query": statement,
        "columns": columns,
        "rows": [[_json_safe(cell) for cell in row] for row in rows],
        "returned_rows": len(rows),
        "truncated": truncated,
        "metrics": {
            "execution_ms": round(float(doc.get("Execution Time", 0)), 2),
            "planning_ms": round(float(doc.get("Planning Time", 0)), 2),
            "plan_rows": int(root.get("Actual Rows", 0) or 0),
        },
        "plan": root,
        "raw_plan": doc,
    }


def drop_index(name: str) -> None:
    with ddl_engine.connect() as conn:
        with conn.connection.cursor() as cur:
            cur.execute("SET statement_timeout = '60s'")
            cur.execute("SET lock_timeout = '10s'")
            cur.execute(f"DROP INDEX IF EXISTS public.{_quote_ident(name)}")


def compare_queries(
    sql_a: str, sql_b: str, index_sql: str | None = None
) -> dict[str, Any]:
    kind_a, statement_a = validate_free_sql(sql_a)
    if kind_a != "query":
        raise LabError("Запрос A должен быть SELECT или WITH.")
    kind_b, statement_b = validate_free_sql(sql_b)
    if kind_b != "query":
        raise LabError("Запрос B должен быть SELECT или WITH.")

    index_statement = None
    if index_sql and index_sql.strip():
        index_statement = validate_ddl(index_sql)

    before = {item["name"] for item in index_catalog()}
    baseline = run_sandbox_query(statement_a, limit=50)
    created = None
    dropped = False
    try:
        if index_statement:
            run_ddl(index_statement)
            after = index_catalog()
            new_indexes = [item for item in after if item["name"] not in before]
            if not new_indexes:
                raise LabError(
                    "Индекс не создан: возможно, он уже существует. "
                    "Задайте другое имя индекса."
                )
            created = new_indexes[0]
        optimized = run_sandbox_query(statement_b, limit=50)
    finally:
        if created is not None:
            try:
                drop_index(created["name"])
                dropped = True
            except Exception:  # noqa: BLE001 - индекс мог исчезнуть/занят
                traceback.print_exc()

    baseline_ms = float((baseline.get("metrics") or {}).get("execution_ms") or 0)
    optimized_ms = float((optimized.get("metrics") or {}).get("execution_ms") or 0)
    speedup = round(baseline_ms / optimized_ms, 2) if optimized_ms > 0 else None

    return {
        "kind": "compare",
        "baseline": baseline,
        "optimized": optimized,
        "index": created,
        "index_dropped": dropped,
        "speedup": speedup,
    }


RELOAD_STATE: dict[str, Any] = {
    "running": False,
    "step": 0,
    "total": 0,
    "label": "",
    "started_at": None,
    "finished_at": None,
    "duration_ms": None,
    "error": None,
}
RELOAD_STATE_LOCK = threading.Lock()


def _reload_update(**changes: Any) -> None:
    with RELOAD_STATE_LOCK:
        RELOAD_STATE.update(changes)


def reload_status() -> dict[str, Any]:
    with RELOAD_STATE_LOCK:
        state = dict(RELOAD_STATE)
    total = int(state.get("total") or 0)
    step = int(state.get("step") or 0)
    state["percent"] = min(100, round(step * 100 / total)) if total else 0
    if state.get("running") and state.get("started_at"):
        state["elapsed_ms"] = int((time.time() - state["started_at"]) * 1000)
    else:
        state["elapsed_ms"] = state.get("duration_ms")
    return state


def start_database_reload() -> dict[str, Any]:
    with RELOAD_STATE_LOCK:
        if RELOAD_STATE["running"]:
            raise LabError("Перезаливка базы уже идёт.")
        RELOAD_STATE.update(
            running=True,
            step=0,
            total=0,
            label="Подготовка",
            started_at=time.time(),
            finished_at=None,
            duration_ms=None,
            error=None,
        )
    threading.Thread(target=_reload_worker, daemon=True).start()
    return reload_status()


def _reload_label(statement: str) -> str:
    text = statement.strip()
    match = re.match(r"INSERT\s+INTO\s+([a-z_]+)", text, re.IGNORECASE)
    if match:
        return {
            "customers": "Клиенты",
            "products": "Товары",
            "orders": "Заказы",
            "order_items": "Позиции заказов",
            "events": "События",
            "reservations": "Бронирования",
        }.get(match.group(1).lower(), match.group(1))
    upper = text.upper()
    if upper.startswith("CREATE EXTENSION"):
        return "Расширения"
    if upper.startswith("CREATE TABLE"):
        return "Схема: таблицы"
    if upper.startswith("UPDATE PRODUCTS"):
        return "Атрибуты и теги"
    if upper.startswith("UPDATE CUSTOMERS"):
        return "IP-адреса"
    if upper.startswith("VACUUM"):
        return "VACUUM ANALYZE"
    if upper.startswith("SELECT SETSEED"):
        return "Инициализация seed"
    if upper.startswith("SET "):
        return "Настройки сессии"
    return "SQL"


def _reload_worker() -> None:
    started = time.time()
    try:
        schema_statements = split_sql_statements(
            (DB_INIT_DIR / "01_schema.sql").read_text(encoding="utf-8")
        )
        seed_statements = split_sql_statements(
            (DB_INIT_DIR / "02_seed.sql").read_text(encoding="utf-8")
        )
        total = 1 + len(schema_statements) + len(seed_statements)
        _reload_update(total=total, label="Отключение клиентов")

        with ddl_engine.connect() as conn:
            with conn.connection.cursor() as cur:
                cur.execute("SET statement_timeout = 0")
                cur.execute("SET lock_timeout = '30s'")
                # Перезаливка означает полный сброс: отключаем клиентов,
                # чтобы DROP TABLE не ждал открытых транзакций.
                cur.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = current_database() AND pid <> pg_backend_pid()"
                )
                cur.execute(
                    "DROP TABLE IF EXISTS order_items, events, reservations, "
                    "orders, products, customers, categories CASCADE"
                )
                done = 1
                _reload_update(step=done, label="Удаление старых таблиц")

                for statement in schema_statements + seed_statements:
                    _reload_update(label=_reload_label(statement))
                    cur.execute(statement)
                    done += 1
                    _reload_update(step=done)

        _reload_update(
            running=False,
            step=total,
            label="Готово",
            finished_at=time.time(),
            duration_ms=int((time.time() - started) * 1000),
        )
    except Exception as exc:  # noqa: BLE001 - состояние должно быть видно в UI
        traceback.print_exc()
        _reload_update(
            running=False,
            label="Ошибка",
            error=f"{type(exc).__name__}: {exc}",
            finished_at=time.time(),
            duration_ms=int((time.time() - started) * 1000),
        )


def index_catalog(names: list[str] | None = None) -> list[dict[str, Any]]:
    with engine.connect() as conn:
        rows = conn.exec_driver_sql(INDEX_CATALOG_SQL).mappings().all()
    catalog = [
        {
            "name": row["index_name"],
            "table": row["table_name"],
            "method": row["method"],
            "is_partial": bool(row["is_partial"]),
            "definition": row["definition"],
            "size": row["size"],
            "key_columns": [
                column for column in (row["key_columns"] or []) if column is not None
            ],
        }
        for row in rows
    ]
    if names is not None:
        wanted = set(names)
        catalog = [item for item in catalog if item["name"] in wanted]
    return catalog


def reset_student_indexes() -> list[str]:
    with engine.connect() as conn:
        names = conn.exec_driver_sql(
            """
            SELECT c.relname
            FROM pg_index i
            JOIN pg_class c ON c.oid = i.indexrelid
            JOIN pg_class t ON t.oid = i.indrelid
            JOIN pg_namespace n ON n.oid = t.relnamespace
            WHERE n.nspname = 'public'
              AND i.indisvalid
              AND NOT i.indisprimary
              AND NOT EXISTS (
                  SELECT 1 FROM pg_constraint con WHERE con.conindid = i.indexrelid
              )
            ORDER BY c.relname
            """
        ).scalars().all()
    dropped: list[str] = []
    with ddl_engine.connect() as conn:
        with conn.connection.cursor() as cur:
            cur.execute("SET statement_timeout = '120s'")
            for name in names:
                cur.execute(f"DROP INDEX IF EXISTS public.{_quote_ident(name)}")
                dropped.append(str(name))
    return dropped


def schema_snapshot() -> dict[str, Any]:
    with engine.connect() as conn:
        columns = conn.exec_driver_sql(
            """
            SELECT table_name, column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
            """
        ).mappings().all()
        tables = conn.exec_driver_sql(
            """
            SELECT c.relname AS table_name,
                   GREATEST(c.reltuples, 0)::bigint AS estimated_rows,
                   pg_size_pretty(pg_total_relation_size(c.oid)) AS size
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'r'
            ORDER BY c.relname
            """
        ).mappings().all()
    catalog = index_catalog()

    table_map: dict[str, dict[str, Any]] = {}
    for row in tables:
        table_map[row["table_name"]] = {
            "name": row["table_name"],
            "estimated_rows": int(row["estimated_rows"]),
            "size": row["size"],
            "columns": [],
            "indexes": [],
        }
    for row in columns:
        table = table_map.setdefault(
            row["table_name"],
            {"name": row["table_name"], "estimated_rows": 0, "size": "—", "columns": [], "indexes": []},
        )
        table["columns"].append(
            {
                "name": row["column_name"],
                "type": row["data_type"],
                "nullable": row["is_nullable"] == "YES",
            }
        )
    for index in catalog:
        table = table_map.get(index["table"])
        if table is not None:
            table["indexes"].append(index)
    return {"tables": sorted(table_map.values(), key=lambda item: item["name"])}


def health() -> dict[str, Any]:
    with engine.connect() as conn:
        tables = conn.exec_driver_sql(
            """
            SELECT count(*) FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'r'
            """
        ).scalar()
        indexes = conn.exec_driver_sql(
            "SELECT count(*) FROM pg_index i JOIN pg_class t ON t.oid = i.indrelid "
            "JOIN pg_namespace n ON n.oid = t.relnamespace WHERE n.nspname = 'public'"
        ).scalar()
    return {"ok": True, "tables": int(tables or 0), "indexes": int(indexes or 0)}
