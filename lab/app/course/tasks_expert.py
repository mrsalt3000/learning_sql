"""Задачи Expert: модули 13–16."""

from __future__ import annotations

from .tasks_common import manual_task, sql_task

TASKS = [
    # Модуль 13
    sql_task(
        "fintech_expert_13_001", 13, "query",
        "Долгие транзакции",
        "Найти процессы, которые держат снимок.",
        "<p>Долгая транзакция мешает vacuum удалять мёртвые версии и может удерживать "
        "блокировки. <code>pg_stat_activity</code> показывает <code>xact_start</code> и запрос.</p>",
        "<p>Верните <code>pid</code>, <code>state</code>, <code>xact_start</code>, "
        "<code>duration</code>, <code>query</code> для активных транзакций старше 5 минут. "
        "Сортируйте по <code>xact_start</code>.</p>",
        ["pg_stat_activity"],
        ["Фильтр xact_start IS NOT NULL.", "now() - xact_start > interval '5 minutes'.",
         "Сортировка по xact_start."],
        """SELECT pid, state, xact_start,
       now() - xact_start AS duration,
       query
FROM pg_stat_activity
WHERE xact_start IS NOT NULL
  AND state <> 'idle'
  AND now() - xact_start > interval '5 minutes'
ORDER BY xact_start""",
        "<p>В учебной базе результат, скорее всего, пуст. Для упражнения запустите "
        "<code>BEGIN; SELECT ...; pg_sleep(360);</code> в отдельной сессии.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "logistics_expert_13_002", 13, "query",
        "Память под кэш: shared_buffers и effective_cache_size",
        "Сравнить настройки памяти и их единицы.",
        "<p><code>shared_buffers</code> — реальный кэш страниц PostgreSQL, "
        "<code>effective_cache_size</code> — подсказка планировщику о доступном кэше ОС, "
        "а не выделенная память. Оба параметра влияют на план, но по-разному.</p>",
        "<p>Верните <code>name</code>, <code>setting</code>, <code>unit</code> для параметров "
        "<code>shared_buffers</code>, <code>effective_cache_size</code> и <code>work_mem</code>. "
        "Сортируйте по <code>name</code>.</p>",
        ["pg_settings"],
        ["SELECT из pg_settings.", "WHERE name IN (...).", "Сортировка по name."],
        """SELECT name, setting, unit
FROM pg_settings
WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem')
ORDER BY name""",
        "<p><code>work_mem</code> выделяется на операцию сортировки или хэша, а не на запрос "
        "целиком. <code>effective_cache_size</code> не резервирует память: это оценка, "
        "которая помогает планировщику выбрать индексный путь.</p>",
        order=True,
        difficulty=3,
    ),
    manual_task(
        "fintech_expert_13_003", 13, "design",
        "Настройка autovacuum",
        "Пороги, стоимость и мониторинг.",
        "<p>Autovacuum запускается по порогам мёртвых строк. Для большой таблицы "
        "глобальные настройки могут быть слишком редкими; для маленькой — слишком частыми.</p>",
        "<p>Предложите настройки для <code>fintech.transactions</code> с интенсивной записью. "
        "Опишите метрики, пороги и проверку.</p>",
        ["fintech.transactions"],
        ["autovacuum_vacuum_scale_factor, threshold.",
         "pg_stat_user_tables: n_dead_tup, last_autovacuum.",
         "Не отключайте autovacuum глобально."],
        """ALTER TABLE fintech.transactions SET (
    autovacuum_vacuum_scale_factor = 0.02,
    autovacuum_vacuum_threshold = 1000,
    autovacuum_analyze_scale_factor = 0.01
);""",
        "<p><b>Метрики:</b> n_dead_tup, n_live_tup, last_autovacuum, bloat. "
        "<b>Порог:</b> доля мёртвых строк, а не абсолютное число. <b>Проверка:</b> "
        "нагрузочный тест и наблюдение, что vacuum успевает. <b>Риск:</b> слишком частый "
        "vacuum тратит I/O.</p>",
        rubric=[
            "Настройки привязаны к нагрузке.",
            "Указаны метрики и пороги.",
            "Учтена цена частого vacuum.",
        ],
        difficulty=4,
    ),
    manual_task(
        "logistics_expert_13_004", 13, "design",
        "Схема мониторинга",
        "Какие метрики и как часто снимать.",
        "<p>Мониторинг PostgreSQL — это не один график. Нужны latency, ошибки, блокировки, "
        "репликация, bloat, WAL и диски. Метрики должны иметь владельца и порог.</p>",
        "<p>Предложите набор метрик и таблиц/представлений для мониторинга стенда. "
        "Опишите алерты и реакцию.</p>",
        ["pg_stat_activity", "pg_stat_database", "pg_stat_user_tables"],
        ["p95/p99 latency, errors, locks, replication lag.",
         "Порог и действие для каждого алерта.",
         "Не хранить высокочастотные метрики в той же БД без нужды."],
        """SELECT
    (SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock') AS waiting_locks,
    (SELECT max(now() - xact_start) FROM pg_stat_activity
      WHERE xact_start IS NOT NULL) AS longest_tx,
    (SELECT sum(n_dead_tup) FROM pg_stat_user_tables) AS dead_tuples;""",
        "<p><b>Минимум:</b> доступность, p95/p99, ошибки, ожидания блокировок, долгие "
        "транзакции, lag реплик, размер БД/WAL, dead tuples. <b>Алерт</b> должен иметь "
        "порог и runbook. <b>Реакция:</b> сначала диагностика, потом действие.</p>",
        rubric=[
            "Покрыты доступность, latency, блокировки, репликация, место.",
            "У каждого алерта есть порог и реакция.",
            "Учтена стоимость сбора метрик.",
        ],
        difficulty=4,
    ),
    manual_task(
        "fintech_expert_13_005", 13, "performance",
        "Wraparound и заморозка",
        "Почему age(datfrozenxid) критичен.",
        "<p>XID — 32-битный счётчик. При приближении к пределу PostgreSQL начинает "
        "аварийную заморозку и может остановить запись. <code>age(datfrozenxid)</code> "
        "показывает запас.</p>",
        "<p>Опишите диагностику, пороги и действия. Почему <code>VACUUM FULL</code> — "
        "не первый выбор?</p>",
        ["pg_database", "pg_class"],
        ["SELECT datname, age(datfrozenxid) FROM pg_database.",
         "autovacuum_freeze_max_age, vacuum_freeze_table_age.",
         "VACUUM (FREEZE) вместо FULL, если bloat не главная проблема."],
        """SELECT datname, age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY xid_age DESC;""",
        "<p><b>Диагностика:</b> age по базам и таблицам. <b>Порог:</b> задолго до "
        "<code>autovacuum_freeze_max_age</code>. <b>Действие:</b> VACUUM (FREEZE), "
        "проверка долгих транзакций и слотов репликации. <b>VACUUM FULL</b> блокирует "
        "таблицу и переписывает её — это лечение bloat, а не профилактика wraparound.</p>",
        rubric=[
            "Показан запрос age(datfrozenxid).",
            "Объяснены пороги и профилактика.",
            "Разделены VACUUM FULL и FREEZE.",
        ],
        difficulty=4,
    ),
    manual_task(
        "logistics_expert_13_006", 13, "performance",
        "Ошибка оценки плана",
        "Actual rows в 100 раз больше estimated.",
        "<p>Ошибка оценки ведёт к неверному методу JOIN и нехватке памяти. Причины: "
        "устаревшая статистика, корреляция, функция в предикате, неверная селективность.</p>",
        "<p>Дан план с <code>estimated rows = 10</code> и <code>actual rows = 10000</code> "
        "на узле. Опишите порядок диагностики и варианты исправления.</p>",
        ["logistics.shipment_events"],
        ["EXPLAIN (ANALYZE, BUFFERS).",
         "pg_stats: n_distinct, correlation, histogram.",
         "Extended statistics для коррелированных столбцов."],
        """EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM logistics.shipment_events
WHERE shipment_id = 42 AND event_type = 'delivered';

CREATE STATISTICS st_shipment_event (dependencies, ndistinct)
ON shipment_id, event_type FROM logistics.shipment_events;""",
        "<p><b>Порядок:</b> найти узел с расхождением → проверить статистику → проверить "
        "корреляцию/функции → обновить ANALYZE → при необходимости extended statistics → "
        "переписать запрос. <b>Не делать:</b> крутить cost-константы без гипотезы.</p>",
        rubric=[
            "Найден узел с расхождением.",
            "Проверены статистика и корреляция.",
            "Предложены ANALYZE/extended statistics/переписывание.",
        ],
        difficulty=5,
    ),

    # Модуль 14
    sql_task(
        "ecommerce_expert_14_001", 14, "query",
        "Выручка по статусам, месяцам и итогу",
        "GROUPING SETS.",
        "<p><code>GROUPING SETS</code> позволяет получить несколько уровней агрегации "
        "одним запросом. NULL в результате может означать «итог», поэтому для различения "
        "используют <code>GROUPING()</code>.</p>",
        "<p>Верните <code>status</code>, <code>month</code>, <code>orders</code>, "
        "<code>revenue</code> за 2025 год по наборам: статус, месяц, общий итог. "
        "Сортируйте по <code>status NULLS LAST</code>, <code>month NULLS LAST</code>.</p>",
        ["ecommerce.orders"],
        ["GROUP BY GROUPING SETS ((status), (month), ()).",
         "month = date_trunc('month', created_at).",
         "NULLS LAST в сортировке."],
        """SELECT status,
       date_trunc('month', created_at) AS month,
       count(*) AS orders,
       round(sum(total_amount), 2) AS revenue
FROM ecommerce.orders
WHERE created_at >= '2025-01-01'
  AND created_at <  '2026-01-01'
GROUP BY GROUPING SETS (
    (status),
    (date_trunc('month', created_at)),
    ()
)
ORDER BY status NULLS LAST, month NULLS LAST""",
        "<p>Строка с <code>status IS NULL</code> и <code>month IS NULL</code> — общий итог. "
        "Если в данных есть настоящий NULL, <code>GROUPING()</code> поможет отличить его "
        "от агрегированного.</p>",
        order=True,
        difficulty=4,
    ),
    sql_task(
        "fintech_expert_14_002", 14, "query",
        "Медиана суммы операции",
        "percentile_cont WITHIN GROUP.",
        "<p>Ordered-set агрегаты учитывают порядок значений. "
        "<code>percentile_cont(0.5)</code> — интерполированная медиана, "
        "<code>percentile_disc</code> — фактическое значение.</p>",
        "<p>Верните одно значение <code>median</code> — медиану <code>amount</code> "
        "завершённых операций, округлённую до копеек.</p>",
        ["fintech.transactions"],
        ["percentile_cont(0.5) WITHIN GROUP (ORDER BY amount).",
         "Фильтр status = 'completed'.", "Приведение к numeric перед round."],
        """SELECT round(
           percentile_cont(0.5) WITHIN GROUP (ORDER BY amount)::numeric,
           2
       ) AS median
FROM fintech.transactions
WHERE status = 'completed'""",
        "<p><code>percentile_cont</code> возвращает <code>double precision</code>; "
        "для денежного округления приведите к <code>numeric</code>. Иначе можно получить "
        "артефакт двоичной плавающей точки.</p>",
        difficulty=4,
    ),
    manual_task(
        "logistics_expert_14_003", 14, "design",
        "Графовая модель маршрутов",
        "Рёбра, веса и транзитивное замыкание.",
        "<p>Маршруты — это граф: точки и переходы. Для частых запросов достижимости "
        "можно хранить замыкание, но его нужно поддерживать при изменении рёбер.</p>",
        "<p>Спроектируйте модель для <code>logistics.route_points</code> и запрос "
        "«все достижимые точки». Оцените цену замыкания.</p>",
        ["logistics.route_points", "logistics.routes"],
        ["Adjacency: route_id, seq_no, city.",
         "Closure table: from_point, to_point, cost.",
         "Пересчёт при изменении маршрута."],
        """CREATE TABLE logistics.route_edges (
    route_id   integer NOT NULL REFERENCES logistics.routes(id),
    from_point integer NOT NULL REFERENCES logistics.route_points(id),
    to_point   integer NOT NULL REFERENCES logistics.route_points(id),
    cost       numeric(10, 2) NOT NULL,
    PRIMARY KEY (from_point, to_point)
);""",
        "<p>Adjacency list достаточно для последовательного маршрута. Closure table "
        "оправдана при произвольных графах и частых запросах достижимости. "
        "<b>Цена:</b> O(V²) строк и пересчёт при изменении.</p>",
        rubric=[
            "Выбрана модель под частоту запросов.",
            "Показан запрос достижимости.",
            "Оценена цена замыкания.",
        ],
        difficulty=5,
    ),
    manual_task(
        "fintech_expert_14_004", 14, "design",
        "Свой агрегат",
        "CREATE AGGREGATE и оконное применение.",
        "<p>Свой агрегат задаётся transition-функцией и final-функцией. Для параллельного "
        "выполнения нужна <code>combinefunc</code>, для окон — <code>windowfunc</code> "
        "или обычный агрегат с <code>OVER</code>.</p>",
        "<p>Создайте агрегат, который считает сумму только положительных значений, и "
        "покажите его использование как обычного и оконного агрегата.</p>",
        ["fintech.ledger_entries"],
        ["sfunc(state, value).",
         "FINALFUNC не обязательна.",
         "Для параллели — COMBINEFUNC."],
        """CREATE FUNCTION fintech.add_positive(state numeric, value numeric)
RETURNS numeric LANGUAGE sql IMMUTABLE AS $$
    SELECT coalesce(state, 0) + greatest(coalesce(value, 0), 0);
$$;

CREATE AGGREGATE fintech.sum_positive(numeric) (
    SFUNC = fintech.add_positive,
    STYPE = numeric,
    INITCOND = '0'
);

SELECT fintech.sum_positive(amount) FROM fintech.ledger_entries;""",
        "<p>Агрегат должен корректно обрабатывать NULL и пустой вход. Для оконного "
        "применения агрегат работает как накопительный. Для параллельного плана добавьте "
        "<code>COMBINEFUNC</code> и проверьте <code>PARALLEL SAFE</code>.</p>",
        rubric=[
            "Показаны sfunc и stype.",
            "Учтены NULL и пустой вход.",
            "Объяснено оконное и параллельное применение.",
        ],
        difficulty=5,
    ),
    manual_task(
        "ecommerce_expert_14_005", 14, "performance",
        "KNN и индекс",
        "Nearest neighbor без полного перебора.",
        "<p>KNN через <code>ORDER BY distance LIMIT k</code> без индекса читает все строки "
        "и сортирует. Для ускорения нужен индекс, поддерживающий расстояние (GiST/SP-GiST "
        "или расширение pgvector для векторов).</p>",
        "<p>Для запроса «три товара с ценой, ближайшей к target» предложите индекс и "
        "проверьте план. Объясните, почему обычный B-tree не даёт KNN.</p>",
        ["ecommerce.products"],
        ["ORDER BY abs(unit_price - target) LIMIT 3.",
         "B-tree не поддерживает порядок по выражению расстояния.",
         "Для скалярного расстояния поможет индекс по выражению, для многомерного — GiST."],
        """CREATE INDEX ix_products_price ON ecommerce.products (unit_price);

SELECT id, unit_price
FROM ecommerce.products
ORDER BY abs(unit_price - 1500)
LIMIT 3;""",
        "<p><b>B-tree</b> ускоряет поиск по диапазону цены, но не сортировку по "
        "<code>abs(price - target)</code>. <b>KNN</b> требует индекса, который умеет "
        "возвращать соседей в порядке расстояния. Для одномерного случая можно свести "
        "к двум диапазонам, для многомерного — GiST/SP-GiST/pgvector.</p>",
        rubric=[
            "Объяснено, почему B-tree не KNN.",
            "Предложен подходящий индекс.",
            "Показан план до/после.",
        ],
        difficulty=5,
    ),
    manual_task(
        "ecommerce_expert_14_006", 14, "performance",
        "Границы JSONB",
        "Когда JSONB перестаёт быть удобным.",
        "<p>JSONB не проверяет типы, не поддерживает внешние ключи и плохо подходит для "
        "полей, участвующих в JOIN и инвариантах. GIN ускоряет containment, но не любые "
        "выражения.</p>",
        "<p>Для <code>products.attributes</code> предложите, какие поля вынести в столбцы, "
        "а какие оставить в JSONB. Покажите миграцию и влияние на индексы.</p>",
        ["ecommerce.products"],
        ["Вынести brand, color, warranty_months, если по ним фильтруют.",
         "Оставить редкие/разреженные атрибуты.",
         "GIN по jsonb_path_ops для containment."],
        """ALTER TABLE ecommerce.products
    ADD COLUMN brand text,
    ADD COLUMN warranty_months integer;

UPDATE ecommerce.products
SET brand = attributes->>'brand',
    warranty_months = (attributes->>'warranty_months')::int;

CREATE INDEX ix_products_brand ON ecommerce.products (brand);""",
        "<p><b>Вынести:</b> поля с JOIN, ограничениями, частыми фильтрами и типами. "
        "<b>Оставить:</b> разреженные, редко используемые атрибуты. <b>Миграция:</b> "
        "добавить столбцы, backfill, переключить чтение, потом убрать из JSONB. "
        "<b>Индекс:</b> B-tree по вынесенным полям эффективнее GIN для равенства.</p>",
        rubric=[
            "Разделены поля по характеру доступа.",
            "Показана миграция.",
            "Сравнены B-tree и GIN.",
        ],
        difficulty=5,
    ),

    # Модуль 15
    sql_task(
        "logistics_expert_15_001", 15, "query",
        "Крупнейшие таблицы",
        "pg_total_relation_size.",
        "<p>Размер таблицы включает heap, TOAST и индексы. Для capacity planning нужны "
        "и абсолютные размеры, и динамика роста.</p>",
        "<p>Верните <code>table_name</code>, <code>total_size</code>, <code>bytes</code> "
        "для 10 крупнейших таблиц схем <code>ecommerce</code>, <code>hr</code>, "
        "<code>fintech</code>, <code>logistics</code>. Сортируйте по <code>bytes</code> "
        "по убыванию.</p>",
        ["pg_class", "pg_namespace"],
        ["pg_total_relation_size(c.oid).", "pg_size_pretty(...).",
         "Фильтр relkind = 'r'."],
        """SELECT c.relname AS table_name,
       pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size,
       pg_total_relation_size(c.oid) AS bytes
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname IN ('ecommerce', 'hr', 'fintech', 'logistics')
  AND c.relkind = 'r'
ORDER BY bytes DESC
LIMIT 10""",
        "<p><code>pg_total_relation_size</code> включает индексы; "
        "<code>pg_relation_size</code> — только heap. Для планирования места нужен первый.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "logistics_expert_15_002", 15, "query",
        "Текущее состояние перевозки",
        "Последнее событие через DISTINCT ON.",
        "<p>Event sourcing хранит события, а состояние — проекция. Последнее событие "
        "определяется временем и стабильным ключом <code>id</code>.</p>",
        "<p>Верните <code>shipment_id</code>, <code>event_type</code>, <code>event_time</code>, "
        "<code>ingestion_time</code> последнего события каждой перевозки. "
        "Сортируйте по <code>shipment_id</code>.</p>",
        ["logistics.shipment_events"],
        ["DISTINCT ON (shipment_id).",
         "ORDER BY shipment_id, event_time DESC, id DESC."],
        """SELECT DISTINCT ON (shipment_id)
       shipment_id, event_type, event_time, ingestion_time
FROM logistics.shipment_events
ORDER BY shipment_id, event_time DESC, id DESC""",
        "<p>Если использовать только <code>max(event_time)</code>, при двух событиях с "
        "одинаковым временем результат неоднозначен. Ключ <code>id</code> разрешает ничью.</p>",
        order=True,
        difficulty=3,
    ),
    manual_task(
        "fintech_expert_15_003", 15, "design",
        "Стратегия шардирования",
        "Ключ, маршрутизация и перекос.",
        "<p>Шардирование делит данные по ключу. Ключ должен поддерживать частые запросы "
        "и равномерно распределять нагрузку. Плохой ключ создаёт горячий шард.</p>",
        "<p>Предложите шардирование <code>fintech.transactions</code> по пользователю, "
        "счёту или времени. Опишите маршрутизацию, resharding и запросы через шарды.</p>",
        ["fintech.transactions", "fintech.accounts"],
        ["Ключ по account_id сохраняет локальность операций.",
         "Время даёт горячий текущий шард.",
         "Resharding требует двойной записи/миграции."],
        """-- Пример логического шарда
CREATE TABLE fintech.transactions_shard_00 (LIKE fintech.transactions INCLUDING ALL);
CREATE TABLE fintech.transactions_shard_01 (LIKE fintech.transactions INCLUDING ALL);
-- Маршрутизация: shard = hash(account_id) % N""",
        "<p><b>Ключ:</b> <code>account_id</code> или <code>user_id</code> — запросы по счёту "
        "локальны. <b>Время</b> создаёт горячий шард. <b>Resharding:</b> план миграции, "
        "двойная запись, проверка, переключение. <b>Запросы через шарды:</b> scatter-gather "
        "дорог, поэтому ключ должен совпадать с частым фильтром.</p>",
        rubric=[
            "Ключ выбран под запросы.",
            "Объяснён перекос.",
            "Есть план resharding.",
        ],
        difficulty=5,
    ),
    manual_task(
        "logistics_expert_15_004", 15, "design",
        "Event store и проекции",
        "Append-only журнал, версии и replay.",
        "<p>Event store хранит события неизменяемо. Состояние строится проекцией. "
        "Нужны версия события, идемпотентность и стратегия replay.</p>",
        "<p>Спроектируйте event store для перевозок: таблица, ключи, версия агрегата, "
        "проекция текущего статуса и переигрывание.</p>",
        ["logistics.shipment_events", "logistics.shipments"],
        ["PK (aggregate_id, version).",
         "UNIQUE (aggregate_id, version) для оптимистичной блокировки.",
         "Проекция обновляется в той же транзакции или асинхронно."],
        """CREATE TABLE logistics.shipment_event_store (
    shipment_id  integer NOT NULL,
    version      integer NOT NULL,
    event_type   text NOT NULL,
    payload      jsonb NOT NULL,
    occurred_at  timestamptz NOT NULL,
    PRIMARY KEY (shipment_id, version)
);""",
        "<p><b>Append-only:</b> события не обновляются. <b>Версия:</b> защищает от "
        "конкурентной записи. <b>Проекция:</b> таблица текущего статуса, обновляемая "
        "в той же транзакции или через outbox. <b>Replay:</b> перечитать события и "
        "пересобрать проекцию.</p>",
        rubric=[
            "Есть версия агрегата и защита от конфликтов.",
            "Описана проекция.",
            "Есть стратегия replay.",
        ],
        difficulty=5,
    ),
    manual_task(
        "fintech_expert_15_005", 15, "performance",
        "Параллельный запрос",
        "Когда parallel query помогает и когда мешает.",
        "<p>Параллельные планы ускоряют большие сканы и агрегации, но расходуют CPU и "
        "память. На стенде параллелизм намеренно выключен; для упражнения его включают "
        "точечно.</p>",
        "<p>Сравните план агрегации по <code>fintech.transactions</code> с "
        "<code>max_parallel_workers_per_gather = 0</code> и <code>= 2</code>. "
        "Опишите метрики и ограничения.</p>",
        ["fintech.transactions"],
        ["EXPLAIN (ANALYZE, BUFFERS).",
         "Gather/Gather Merge в плане.",
         "Проверьте work_mem и количество workers."],
        """SET max_parallel_workers_per_gather = 2;
EXPLAIN (ANALYZE, BUFFERS)
SELECT status, count(*), sum(amount)
FROM fintech.transactions
GROUP BY status;""",
        "<p><b>Помогает:</b> большие сканы, агрегации, hash join. <b>Мешает:</b> маленькие "
        "запросы, высокая конкуренция за CPU, ограниченная память. <b>Метрики:</b> wall time, "
        "CPU, buffers, temporary I/O. <b>Проверка:</b> результат должен совпадать.</p>",
        rubric=[
            "Сравнены планы с параллелизмом и без.",
            "Указаны метрики и ограничения.",
            "Проверена эквивалентность результата.",
        ],
        difficulty=5,
    ),
    manual_task(
        "fintech_expert_15_006", 15, "performance",
        "UUID или bigint",
        "Цена случайного ключа.",
        "<p>Случайный UUID v4 фрагментирует B-tree и увеличивает размер индекса. "
        "UUID v7/ULID сортируемы по времени. <code>bigint identity</code> компактнее, "
        "но раскрывает количество и усложняет слияние источников.</p>",
        "<p>Сравните три варианта для <code>fintech.transactions.id</code> по размеру, "
        "локальности вставки и удобству слияния.</p>",
        ["fintech.transactions"],
        ["Размер: bigint 8 байт, uuid 16 байт.",
         "UUID v4 — случайная вставка в B-tree.",
         "UUID v7 — время в старших битах."],
        """-- bigint identity
id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY;

-- UUID v7 (пример типа, генерация зависит от расширения/приложения)
id uuid PRIMARY KEY;""",
        "<p><b>bigint</b> — лучший размер и локальность, но требует координации при слиянии. "
        "<b>UUID v4</b> — глобальная уникальность ценой random I/O. <b>UUID v7</b> — "
        "компромисс: уникальность и сортируемость. <b>Выбор</b> зависит от архитектуры, "
        "а не от моды.</p>",
        rubric=[
            "Сравнены размер и локальность.",
            "Учтено слияние источников.",
            "Различены UUID v4 и v7.",
        ],
        difficulty=4,
    ),

    # Модуль 16
    sql_task(
        "fintech_expert_16_001", 16, "query",
        "Отставание реплик",
        "pg_stat_replication.",
        "<p>Реплика отстаёт по WAL. <code>replay_lag</code> показывает задержку применения, "
        "<code>sent_lsn</code>/<code>replay_lsn</code> — позиции.</p>",
        "<p>Верните <code>client_addr</code>, <code>state</code>, <code>sent_lsn</code>, "
        "<code>replay_lsn</code>, <code>replay_lag</code> для реплик. "
        "Сортируйте по <code>client_addr</code>.</p>",
        ["pg_stat_replication"],
        ["SELECT из pg_stat_replication.", "Приведите LSN к text.", "Сортировка."],
        """SELECT client_addr::text,
       state,
       sent_lsn::text,
       replay_lsn::text,
       replay_lag
FROM pg_stat_replication
ORDER BY client_addr""",
        "<p>На одиночном стенде результат пуст. Для упражнения нужен второй экземпляр "
        "или логическая репликация.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "logistics_expert_16_002", 16, "query",
        "Размер таблиц и индексов",
        "Capacity planning по схеме.",
        "<p>Для планирования места нужны heap и индексы отдельно: индексы могут занимать "
        "больше самой таблицы.</p>",
        "<p>Верните <code>table_name</code>, <code>table_size</code>, <code>index_size</code> "
        "для пяти крупнейших таблиц <code>logistics</code> по размеру heap. "
        "Сортируйте по размеру heap по убыванию.</p>",
        ["pg_class", "pg_namespace"],
        ["pg_relation_size и pg_indexes_size.", "pg_size_pretty.",
         "Фильтр relkind = 'r'."],
        """SELECT c.relname AS table_name,
       pg_size_pretty(pg_relation_size(c.oid)) AS table_size,
       pg_size_pretty(pg_indexes_size(c.oid)) AS index_size
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = 'logistics' AND c.relkind = 'r'
ORDER BY pg_relation_size(c.oid) DESC
LIMIT 5""",
        "<p><code>pg_indexes_size</code> суммирует все индексы таблицы. Для capacity "
        "нужно учитывать и TOAST, поэтому в отчёте часто используют "
        "<code>pg_total_relation_size</code>.</p>",
        order=True,
        difficulty=3,
    ),
    manual_task(
        "fintech_expert_16_003", 16, "design",
        "HA-архитектура",
        "Primary, replica, quorum и fencing.",
        "<p>HA — это не только реплика. Нужны обнаружение отказа, выбор нового primary, "
        "fencing старого и переключение клиентов. Без fencing возможен split-brain.</p>",
        "<p>Спроектируйте HA для <code>fintech</code>: топология, RPO/RTO, failover, "
        "мониторинг и проверка.</p>",
        ["fintech.transactions"],
        ["Sync/async replication и RPO.",
         "Quorum/witness и fencing.",
         "VIP/прокси и retry на клиенте."],
        """-- Проверка текущего primary
SELECT pg_is_in_recovery();

-- Синхронная реплика (пример)
ALTER SYSTEM SET synchronous_standby_names = 'FIRST 1 (replica1)';""",
        "<p><b>Топология:</b> primary + sync replica + async replica. <b>RPO</b> определяет "
        "sync/async. <b>Failover:</b> quorum/witness, fencing старого primary, promotion. "
        "<b>Клиенты:</b> VIP/прокси и retry. <b>Проверка:</b> учения с остановкой primary.</p>",
        rubric=[
            "Заданы RPO/RTO.",
            "Есть fencing и quorum.",
            "Описаны клиенты и проверка.",
        ],
        difficulty=5,
    ),
    manual_task(
        "logistics_expert_16_004", 16, "design",
        "План online-миграции",
        "Без длинных блокировок и с откатом.",
        "<p>Миграция меняет схему при работающем приложении. Опасны <code>ACCESS EXCLUSIVE</code> "
        "блокировки, переписывание таблицы и долгие транзакции.</p>",
        "<p>Спланируйте миграцию <code>logistics.shipments</code>: добавить обязательный "
        "столбец <code>service_level</code> с default. Опишите шаги, блокировки и откат.</p>",
        ["logistics.shipments"],
        ["ADD COLUMN с константным default в PG 11+ не переписывает таблицу.",
         "Backfill батчами, затем NOT NULL.",
         "VALIDATE CONSTRAINT без долгой блокировки."],
        """ALTER TABLE logistics.shipments
    ADD COLUMN service_level text NOT NULL DEFAULT 'standard';

-- Если default вычисляемый — сначала nullable, backfill, затем NOT NULL
ALTER TABLE logistics.shipments
    ADD CONSTRAINT ck_service_level
    CHECK (service_level IN ('standard', 'express')) NOT VALID;
ALTER TABLE logistics.shipments VALIDATE CONSTRAINT ck_service_level;""",
        "<p><b>Шаги:</b> добавить колонку → backfill батчами → constraint NOT VALID → "
        "VALIDATE → переключить приложение. <b>Блокировки:</b> ADD COLUMN с константным "
        "default в PG 11+ быстрый; VALIDATE берёт ShareUpdateExclusive. <b>Откат:</b> "
        "план обратной миграции и проверка на реплике.</p>",
        rubric=[
            "Учтены блокировки и версия PG.",
            "Backfill и constraint validation разделены.",
            "Есть откат и проверка.",
        ],
        difficulty=5,
    ),
    manual_task(
        "fintech_expert_16_005", 16, "performance",
        "Учение failover",
        "Проверить переключение, а не предположить.",
        "<p>Failover проверяется фактической остановкой primary и наблюдением за "
        "переключением. Нужны метрики времени, потери данных и поведения клиентов.</p>",
        "<p>Составьте протокол учения: предусловия, шаги, ожидаемые результаты, "
        "критерии успеха и откат.</p>",
        ["fintech.transactions"],
        ["Зафиксировать LSN/время до остановки.",
         "Измерить время до нового primary и ошибки клиентов.",
         "Проверить, что старый primary не принимает запись."],
        """-- До учения
SELECT pg_current_wal_lsn(), now();
-- После promotion
SELECT pg_is_in_recovery(), pg_last_wal_replay_lsn();""",
        "<p><b>Предусловия:</b> backup, sync replica, fencing, мониторинг. <b>Шаги:</b> "
        "остановить primary → дождаться promotion → проверить запись/чтение → вернуть старый "
        "узел через pg_rewind. <b>Критерии:</b> RTO, потеря данных в пределах RPO, "
        "отсутствие split-brain. <b>Откат:</b> вернуть topology и проверить.</p>",
        rubric=[
            "Есть измеримые критерии.",
            "Проверяется fencing и split-brain.",
            "Есть план отката.",
        ],
        difficulty=5,
    ),
    manual_task(
        "logistics_expert_16_006", 16, "performance",
        "Учение restore/PITR",
        "Восстановление — единственное доказательство backup.",
        "<p>PITR требует базовой копии и непрерывного архива WAL. Проверка — восстановить "
        "на момент до инцидента и сверить данные.</p>",
        "<p>Составьте протокол: что бэкапить, как проверить, как измерить RPO/RTO, "
        "какие данные сверить.</p>",
        ["logistics.shipment_events"],
        ["pg_basebackup + archive_command.",
         "recovery_target_time.",
         "Сверка контрольных сумм/количеств до и после."],
        """pg_basebackup -h primary -D /backup/base -Ft -z -P

# postgresql.conf на восстановлении
restore_command = 'cp /backup/wal/%f %p'
recovery_target_time = '2025-12-05 12:00:00+00'""",
        "<p><b>Бэкап:</b> base backup + WAL archive. <b>Проверка:</b> восстановить на "
        "отдельный инстанс, применить WAL до target, запустить и сверить контрольные "
        "запросы. <b>RPO/RTO:</b> измерить фактическую потерю и время. <b>Критерий:</b> "
        "данные совпадают, приложение работает.</p>",
        rubric=[
            "Указаны base backup и WAL.",
            "Есть target time и проверка.",
            "Измерены RPO/RTO.",
        ],
        difficulty=5,
    ),
]
