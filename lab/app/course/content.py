"""Метаданные курса: уровни, модули, схемы, глоссарий и антипаттерны."""

from __future__ import annotations

LEVELS = [
    {
        "id": "junior",
        "title": "Junior",
        "subtitle": "Корректный SQL",
        "description": "Запросы, NULL, агрегации, JOIN и безопасные изменения данных.",
        "color": "sky",
        "modules": 4,
    },
    {
        "id": "middle",
        "title": "Middle",
        "subtitle": "Многошаговые преобразования",
        "description": "Подзапросы, CTE, окна, JSONB, транзакции и первые индексы.",
        "color": "emerald",
        "modules": 4,
    },
    {
        "id": "senior",
        "title": "Senior",
        "subtitle": "Проектирование и диагностика",
        "description": "Схемы, аналитика, планы, конкурентность и безопасность.",
        "color": "amber",
        "modules": 4,
    },
    {
        "id": "expert",
        "title": "Expert",
        "subtitle": "Эксплуатация и архитектура",
        "description": "MVCC, WAL, нагрузка, репликация, восстановление и миграции.",
        "color": "rose",
        "modules": 4,
    },
]

MODULES = [
    {
        "n": 1,
        "slug": "m01-basics",
        "level": "junior",
        "title": "Реляционная модель и первые запросы",
        "summary": "Таблицы, типы, SELECT, псевдонимы, ORDER BY и LIMIT.",
        "topics": ["отношения", "типы данных", "SELECT", "ORDER BY", "LIMIT"],
        "schemas": ["ecommerce"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 2,
        "slug": "m02-filtering",
        "level": "junior",
        "title": "WHERE, NULL и трёхзначная логика",
        "summary": "Фильтры, строки, даты, DISTINCT и стабильная пагинация.",
        "topics": ["WHERE", "NULL", "ILIKE", "даты", "DISTINCT", "keyset"],
        "schemas": ["ecommerce", "hr"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 3,
        "slug": "m03-aggregation",
        "level": "junior",
        "title": "Агрегации и JOIN",
        "summary": "GROUP BY, HAVING, все виды JOIN, гранулярность и размножение строк.",
        "topics": ["GROUP BY", "HAVING", "JOIN", "гранулярность"],
        "schemas": ["ecommerce", "logistics"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 4,
        "slug": "m04-changes",
        "level": "junior",
        "title": "Изменение данных и ограничения",
        "summary": "INSERT, UPDATE, DELETE, ограничения, подзапросы и безопасные изменения.",
        "topics": ["DML", "CHECK", "UNIQUE", "подзапросы", "soft delete"],
        "schemas": ["ecommerce", "hr"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 5,
        "slug": "m05-subqueries",
        "level": "middle",
        "title": "Подзапросы, semi/anti-join и LATERAL",
        "summary": "Self-join, EXISTS, ANY/ALL, корреляция, LATERAL и операции множеств.",
        "topics": ["EXISTS", "NOT EXISTS", "LATERAL", "UNION", "INTERSECT"],
        "schemas": ["hr", "ecommerce"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 6,
        "slug": "m06-cte",
        "level": "middle",
        "title": "CTE, рекурсия и деревья",
        "summary": "Материализация, рекурсивные запросы, оргструктуры, графы и защита от циклов.",
        "topics": ["CTE", "MATERIALIZED", "WITH RECURSIVE", "циклы"],
        "schemas": ["hr", "logistics"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 7,
        "slug": "m07-windows",
        "level": "middle",
        "title": "Оконные функции, JSONB и массивы",
        "summary": "Фреймы, временные ряды, ранги, JSONB, массивы и календарь.",
        "topics": ["OVER", "фреймы", "LAG", "jsonb", "unnest", "generate_series"],
        "schemas": ["ecommerce", "hr", "fintech", "logistics"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 8,
        "slug": "m08-transactions",
        "level": "middle",
        "title": "Транзакции, UPSERT и индексы",
        "summary": "RETURNING, UPDATE FROM, view, materialized view, B-tree и EXPLAIN.",
        "topics": ["UPSERT", "RETURNING", "BEGIN", "view", "B-tree", "EXPLAIN"],
        "schemas": ["ecommerce", "fintech"],
        "counts": {"query": 6, "design": 1, "performance": 1},
    },
    {
        "n": 9,
        "slug": "m09-design",
        "level": "senior",
        "title": "Проектирование схем, PL/pgSQL и ETL",
        "summary": "Нормализация, историчность, триггеры, COPY, батчи и идемпотентность.",
        "topics": ["нормализация", "SCD", "PL/pgSQL", "триггеры", "COPY"],
        "schemas": ["hr", "fintech"],
        "counts": {"query": 4, "design": 2, "performance": 2},
    },
    {
        "n": 10,
        "slug": "m10-analytics",
        "level": "senior",
        "title": "Продуктовая аналитика",
        "summary": "Когорты, retention, funnel, RFM, LTV, AOV, MoM/YoY и gaps and islands.",
        "topics": ["когорты", "retention", "funnel", "RFM", "LTV", "gaps and islands"],
        "schemas": ["ecommerce", "hr", "fintech", "logistics"],
        "counts": {"query": 4, "design": 2, "performance": 2},
    },
    {
        "n": 11,
        "slug": "m11-plans",
        "level": "senior",
        "title": "Планы, статистика и индексы",
        "summary": "EXPLAIN ANALYZE, методы доступа, селективность, FTS и партиционирование.",
        "topics": ["EXPLAIN", "ANALYZE", "GIN", "BRIN", "partition pruning"],
        "schemas": ["ecommerce", "logistics"],
        "counts": {"query": 4, "design": 2, "performance": 2},
    },
    {
        "n": 12,
        "slug": "m12-concurrency",
        "level": "senior",
        "title": "Изоляция, блокировки и безопасность",
        "summary": "Уровни изоляции, дедлоки, очереди, роли, GRANT и RLS.",
        "topics": ["Read Committed", "Serializable", "deadlock", "SKIP LOCKED", "RLS"],
        "schemas": ["fintech", "hr"],
        "counts": {"query": 4, "design": 2, "performance": 2},
    },
    {
        "n": 13,
        "slug": "m13-mvcc",
        "level": "expert",
        "title": "MVCC, vacuum, WAL и диагностика",
        "summary": "Видимость версий, bloat, wraparound, память, планировщик и системные представления.",
        "topics": ["MVCC", "vacuum", "WAL", "shared_buffers", "pg_stat_statements"],
        "schemas": ["fintech", "logistics"],
        "counts": {"query": 2, "design": 2, "performance": 2},
    },
    {
        "n": 14,
        "slug": "m14-advanced",
        "level": "expert",
        "title": "Продвинутый SQL",
        "summary": "Графы, KNN через LATERAL, grouping sets, ordered-set и свои агрегаты.",
        "topics": ["графы", "KNN", "GROUPING SETS", "percentile", "агрегаты"],
        "schemas": ["ecommerce", "hr", "fintech", "logistics"],
        "counts": {"query": 2, "design": 2, "performance": 2},
    },
    {
        "n": 15,
        "slug": "m15-scale",
        "level": "expert",
        "title": "Высокая нагрузка и физическое проектирование",
        "summary": "Партиции, сжатие, event sourcing, CDC, шардирование и конкуренция за запись.",
        "topics": ["partitioning", "event sourcing", "CDC", "sharding", "UUID"],
        "schemas": ["fintech", "logistics"],
        "counts": {"query": 2, "design": 2, "performance": 2},
    },
    {
        "n": 16,
        "slug": "m16-operations",
        "level": "expert",
        "title": "Репликация, восстановление и миграции",
        "summary": "HA, lag, failover, backup/restore, PITR, online-миграции и capacity planning.",
        "topics": ["репликация", "failover", "PITR", "миграции", "RPO/RTO"],
        "schemas": ["fintech", "logistics"],
        "counts": {"query": 2, "design": 2, "performance": 2},
    },
]

MODULE_BY_SLUG = {module["slug"]: module for module in MODULES}
MODULE_BY_N = {module["n"]: module for module in MODULES}
LEVEL_BY_ID = {level["id"]: level for level in LEVELS}

LEVEL_LABELS = {level["id"]: level["title"] for level in LEVELS}
TYPE_LABELS = {
    "query": "SQL-запрос",
    "design": "Проектирование",
    "performance": "Диагностика",
}

SCHEMAS = [
    {
        "name": "ecommerce",
        "title": "E-commerce",
        "tagline": "Заказы, оплаты, возвраты и воронка",
        "description": (
            "Магазин с клиентами, товарами, заказами, частичными возвратами, "
            "историей статусов и событиями воронки. Основная схема для Junior и аналитики."
        ),
        "tables": {
            "customers": "Клиенты: профиль, страна, активность, последний IP.",
            "addresses": "Адреса доставки и оплаты, у клиента может быть несколько.",
            "categories": "Дерево категорий через parent_id.",
            "products": "Товары с исторической ценой, JSONB-атрибутами и тегами-массивом.",
            "product_categories": "M:N товар ↔ категория; у товара может быть несколько категорий.",
            "inventory": "Остаток и резерв по товару.",
            "coupons": "Промокоды с процентом скидки и сроком действия.",
            "orders": "Заказы: статус, суммы, отметки paid/shipped/delivered/cancelled.",
            "order_items": "Позиции заказа с исторической ценой покупки.",
            "payments": "Платежи по заказу; возможны неуспешные попытки.",
            "refunds": "Частичные возвраты, привязанные к успешному платежу.",
            "reviews": "Отзывы: оценка 1–5 и необязательный комментарий.",
            "order_status_history": "История переходов статуса заказа.",
            "carts": "Корзины; часть конвертирована в заказ.",
            "cart_items": "Позиции корзины.",
            "customer_events": "События воронки: просмотр, корзина, checkout, покупка.",
        },
    },
    {
        "name": "hr",
        "title": "HR",
        "tagline": "Оргструктура, история и рабочее время",
        "description": (
            "Сотрудники, отделы, история занятости и ставок, начисления, проекты, "
            "табели, отпуска и производственный календарь."
        ),
        "tables": {
            "departments": "Отделы с иерархией через parent_id.",
            "positions": "Должности с грейдом и вилкой зарплаты.",
            "employees": "Сотрудники; manager_id задаёт оргструктуру.",
            "employment_history": "Интервалы работы в отделе и должности; интервалы не пересекаются.",
            "salary_history": "История договорной ставки, отдельно от начислений.",
            "salaries": "Начисления за расчётный период: база, бонус, удержания.",
            "projects": "Проекты с бюджетом и периодом.",
            "project_members": "Участие сотрудника в проекте и доля занятости.",
            "time_entries": "Списания часов по дням и проектам.",
            "vacations": "Отпуска, больничные и другие отсутствия.",
            "performance_reviews": "Оценки сотрудников и ревьюер.",
            "work_calendar": "Рабочие дни и плановые часы на 2024–2025.",
        },
    },
    {
        "name": "fintech",
        "title": "Fintech",
        "tagline": "Многовалютный ledger и двойная запись",
        "description": (
            "Счета, транзакции, проводки, курсы валют, карты, KYC и fraud-события. "
            "Проводки сбалансированы по каждой валюте; исправления — компенсирующие операции."
        ),
        "tables": {
            "users": "Клиенты и статус KYC.",
            "account_types": "Типы счетов и нормальное сальдо (debit/credit).",
            "accounts": "Счета клиентов в разных валютах.",
            "merchants": "Торговые точки.",
            "merchant_categories": "Категории торговых точек.",
            "transaction_categories": "Категории операций с иерархией.",
            "transactions": "Операции с idempotency_key, направлением и статусом.",
            "cards": "Карты, привязанные к счетам.",
            "currency_rates": "Курсы валют на дату.",
            "ledger_entries": "Проводки двойной записи: debit и credit на одну сумму.",
            "kyc_documents": "Синтетические документы KYC и их статусы.",
            "fraud_events": "Срабатывания antifraud-правил.",
            "transaction_status_history": "История статусов операции.",
            "ingestion_batches": "Пакеты загрузки с идемпотентным ключом.",
        },
    },
    {
        "name": "logistics",
        "title": "Logistics",
        "tagline": "Маршруты, посылки и события доставки",
        "description": (
            "Склады, транспорт, водители, маршруты, посылки, события и попытки доставки. "
            "Event time и ingestion time различаются; последнее событие определяется временем и id."
        ),
        "tables": {
            "customers": "Получатели.",
            "warehouses": "Склады и их ёмкость.",
            "vehicles": "Транспорт склада.",
            "drivers": "Водители склада.",
            "routes": "Маршруты с транспортом и водителем.",
            "route_points": "Точки маршрута с уникальным seq_no.",
            "shipments": "Перевозки с обещанным сроком и статусом.",
            "packages": "Посылки внутри перевозки.",
            "shipment_events": "События перевозки: event_time и ingestion_time.",
            "package_events": "События посылок.",
            "delivery_attempts": "Попытки доставки и их исход.",
        },
    },
]

SCHEMA_BY_NAME = {schema["name"]: schema for schema in SCHEMAS}

GLOSSARY = [
    ("Гранулярность", "Уровень детализации строки: одна строка на заказ, на позицию заказа или на день."),
    ("Кардинальность", "Количество уникальных значений в столбце; влияет на выбор плана и индекса."),
    ("Селективность", "Доля строк, проходящих предикат; высокая селективность — мало строк."),
    ("MVCC", "Механизм многоверсионности PostgreSQL: читатели видят снимок, не блокируя писателей."),
    ("Bloat", "Раздувание таблицы или индекса мёртвыми версиями строк."),
    ("WAL", "Write-Ahead Log: журнал изменений, нужный для восстановления и репликации."),
    ("PITR", "Point-in-Time Recovery — восстановление на момент времени по базовой копии и WAL."),
    ("RLS", "Row-Level Security: политики, ограничивающие видимые строки для роли."),
    ("Partition pruning", "Отсечение партиций, которые не нужны для запроса."),
    ("Gaps and islands", "Поиск непрерывных интервалов и пропусков в последовательности."),
    ("Idempotency key", "Ключ, по которому повторная операция не создаёт второй эффект."),
    ("Event time / ingestion time", "Время события и время попадания события в хранилище."),
]

ANTIPATTERNS = [
    ("SELECT * в контракте", "Лишние данные, нестабильный интерфейс и лишнее чтение.", "Перечисляйте нужные столбцы."),
    ("DISTINCT вместо исправления JOIN", "Прячет размножение строк, но не исправляет гранулярность.", "Сначала определите зерно результата."),
    ("NOT IN с NULL", "Пустой результат из-за трёхзначной логики.", "Используйте NOT EXISTS или исключите NULL."),
    ("Float для денег", "Накопление ошибки округления.", "numeric с явной точностью."),
    ("Глубокий OFFSET", "Чем дальше страница, тем больше строк читается впустую.", "Keyset pagination по (created_at, id)."),
    ("Функция над столбцом в WHERE", "Индекс по столбцу не используется.", "Expression index или переписать предикат."),
    ("CTE «всегда быстрее»", "Материализация может ухудшить план.", "Сравнивайте EXPLAIN до и после."),
    ("LAST_VALUE без фрейма", "Возвращает последнюю строку текущего фрейма, а не раздела.", "Явно задайте ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING."),
    ("FOR UPDATE без модели", "Лишние ожидания и дедлоки.", "Опишите порядок захвата и используйте NOWAIT/SKIP LOCKED осознанно."),
    ("Планировочные настройки вместо диагностики", "Симптом лечится, причина остаётся.", "Гипотеза → измерение → возврат настроек."),
]
