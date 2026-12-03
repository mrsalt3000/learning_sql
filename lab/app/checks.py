from __future__ import annotations

from typing import Any

INDEX_NODE_TYPES = ("Index Scan", "Index Only Scan", "Bitmap Index Scan")


def collect_nodes(node: dict[str, Any]):
    yield node
    for child in node.get("Plans", []) or []:
        yield from collect_nodes(child)


def _round_ms(value: Any) -> float:
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0


def evaluate(task: dict[str, Any], doc: dict[str, Any], catalog: list[dict[str, Any]]):
    spec = task["checks"]
    root = doc.get("Plan", {})
    nodes = list(collect_nodes(root))
    node_types = [str(node.get("Node Type", "")) for node in nodes]
    used_names = sorted(
        {str(node["Index Name"]) for node in nodes if node.get("Index Name")}
    )
    used_info = [item for item in catalog if item["name"] in used_names]

    required_table = spec.get("required_table")
    table_indexes = [
        item for item in used_info if not required_table or item["table"] == required_table
    ]

    checks: list[dict[str, Any]] = []

    if spec.get("require_index_used"):
        label = (
            f"План использует индекс на таблице {required_table}"
            if required_table
            else "План использует индекс"
        )
        detail = (
            ", ".join(item["name"] for item in table_indexes)
            if table_indexes
            else "Индексов в плане нет: " + ", ".join(dict.fromkeys(node_types))
        )
        checks.append({"label": label, "ok": bool(table_indexes), "detail": detail})

    if spec.get("require_index_only"):
        index_only = [
            node
            for node in nodes
            if node.get("Node Type") == "Index Only Scan"
            and (not required_table or node.get("Relation Name") == required_table)
        ]
        detail = (
            "Index Only Scan: " + ", ".join(str(node.get("Index Name")) for node in index_only)
            if index_only
            else "В плане нет Index Only Scan — значения читаются из heap"
        )
        checks.append({"label": "Используется Index Only Scan", "ok": bool(index_only), "detail": detail})

    if spec.get("require_partial"):
        partial = [item for item in table_indexes if item["is_partial"]]
        checks.append(
            {
                "label": "Используется частичный индекс",
                "ok": bool(partial),
                "detail": (
                    partial[0]["definition"] if partial else "Использованный индекс не имеет предиката WHERE"
                ),
            }
        )

    if spec.get("required_method"):
        method = str(spec["required_method"]).lower()
        matching = [item for item in table_indexes if item["method"].lower() == method]
        checks.append(
            {
                "label": f"Используется индекс метода {method.upper()}",
                "ok": bool(matching),
                "detail": (
                    matching[0]["definition"]
                    if matching
                    else "Методы использованных индексов: "
                    + (", ".join(item["method"] for item in table_indexes) or "—")
                ),
            }
        )

    if spec.get("required_key_columns"):
        required = [column.lower() for column in spec["required_key_columns"]]
        matching = [
            item
            for item in table_indexes
            if [column.lower() for column in item["key_columns"][: len(required)]] == required
        ]
        checks.append(
            {
                "label": "Ключевые колонки индекса в нужном порядке: " + ", ".join(required),
                "ok": bool(matching),
                "detail": (
                    matching[0]["definition"]
                    if matching
                    else "Ключевые колонки: "
                    + (
                        " | ".join(", ".join(item["key_columns"]) for item in table_indexes)
                        or "—"
                    )
                ),
            }
        )

    if spec.get("definition_must_contain"):
        needles = [part.lower() for part in spec["definition_must_contain"]]
        matching = [
            item
            for item in table_indexes
            if all(needle in item["definition"].lower() for needle in needles)
        ]
        checks.append(
            {
                "label": "Индекс построен по нужному выражению",
                "ok": bool(matching),
                "detail": matching[0]["definition"] if matching else "Выражение не найдено в определении индекса",
            }
        )

    max_ms = spec.get("max_ms")
    execution_ms = _round_ms(doc.get("Execution Time"))
    if max_ms is not None:
        checks.append(
            {
                "label": f"Время выполнения ≤ {max_ms} мс",
                "ok": execution_ms <= float(max_ms),
                "detail": f"Execution Time: {execution_ms} мс",
            }
        )

    passed = all(item["ok"] for item in checks)
    return {
        "status": "passed" if passed else "failed",
        "checks": checks,
        "metrics": {
            "execution_ms": execution_ms,
            "planning_ms": _round_ms(doc.get("Planning Time")),
            "rows": int(root.get("Actual Rows", 0) or 0),
            "indexes_used": [
                {
                    "name": item["name"],
                    "table": item["table"],
                    "method": item["method"],
                    "size": item["size"],
                    "definition": item["definition"],
                }
                for item in used_info
            ],
        },
        "plan": root,
        "raw_plan": doc,
    }
