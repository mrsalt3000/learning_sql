from __future__ import annotations

# Каталог заданий. Решения и эталонные запросы НЕ отдаются во фронтенд:
# public_tasks() отфильтровывает служебные поля.

TASKS = [
    {
        "id": "t01",
        "title": "Первый индекс: последние заказы клиента",
        "level": 1,
        "kind": "index",
        "tags": ["B-tree", "составной индекс"],
        "scenario": (
            "Поддержка открывает карточку клиента и показывает 20 последних заказов. "
            "Сейчас запрос читает всю таблицу orders (1.5 млн строк) — это десятки "
            "миллисекунд и полный проход по таблице на каждый просмотр."
        ),
        "goal": (
            "Создайте индекс, после которого выборка заказов клиента 4242 идёт по индексу "
            "и укладывается в 20 мс."
        ),
        "hints": [
            "В запросе есть фильтр по customer_id, сортировка по created_at DESC и LIMIT 20. "
            "Индекс должен начинаться с customer_id, а created_at в нём помогает сортировке. "
            "На малом числе строк планировщик может выбрать Bitmap Index Scan + Sort — это нормально.",
            "Колонки в составном индексе идут в порядке: сначала равенство, потом сортировка. "
            "Пример: CREATE INDEX ... ON orders (customer_id, created_at DESC);",
            "Если план всё ещё Seq Scan, проверьте, что индекс создан именно на orders и что "
            "его колонки начинаются с customer_id.",
        ],
        "starter": "-- Создайте индекс для таблицы orders\n",
        "reference": (
            "SELECT id, status, total_amount, created_at\n"
            "FROM orders\n"
            "WHERE customer_id = 4242\n"
            "ORDER BY created_at DESC\n"
            "LIMIT 20"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "orders",
            "max_ms": 20,
        },
    },
    {
        "id": "t02",
        "title": "Покрывающий индекс: отчёт без чтения таблицы",
        "level": 2,
        "kind": "index",
        "tags": ["Index Only Scan", "INCLUDE"],
        "scenario": (
            "Аналитик просит сумму заказов клиента 777 по статусам. Индекс из первой задачи "
            "ускоряет поиск строк, но значения status и total_amount всё равно читаются из таблицы (heap)."
        ),
        "goal": (
            "Сделайте так, чтобы отчёт выполнялся через Index Only Scan: все нужные колонки "
            "должны лежать в индексе."
        ),
        "hints": [
            "Index Only Scan возможен, когда индекс содержит все колонки запроса: customer_id "
            "(фильтр), status и total_amount (SELECT и GROUP BY).",
            "В PostgreSQL есть INCLUDE: ключевые колонки используются для поиска и порядка, "
            "а дополнительные хранятся в листе индекса. "
            "Пример: CREATE INDEX ... ON orders (customer_id) INCLUDE (status, total_amount);",
            "Если планировщик выбирает ранее созданный индекс, нажмите «Сбросить индексы» "
            "и создайте только покрывающий.",
        ],
        "starter": "-- Покрывающий индекс для отчёта по клиенту\n",
        "reference": (
            "SELECT status, sum(total_amount) AS total\n"
            "FROM orders\n"
            "WHERE customer_id = 777\n"
            "GROUP BY status"
        ),
        "checks": {
            "require_index_only": True,
            "required_table": "orders",
            "max_ms": 30,
        },
    },
    {
        "id": "t03",
        "title": "Частичный индекс для pending-заказов",
        "level": 2,
        "kind": "index",
        "tags": ["partial index", "WHERE"],
        "scenario": (
            "Дашборд раз в минуту открывает 50 последних заказов со статусом pending. "
            "Таких заказов около 5% от 1.5 млн, но обычный индекс по created_at всё равно "
            "тянет много лишних строк."
        ),
        "goal": (
            "Создайте частичный индекс только для pending-заказов; запрос должен использовать "
            "именно его и укладываться в 10 мс."
        ),
        "hints": [
            "Частичный индекс хранит только строки, подходящие под WHERE. Для status = 'pending' "
            "это примерно 75 тыс. строк вместо 1.5 млн.",
            "Пример: CREATE INDEX ... ON orders (created_at DESC) WHERE status = 'pending';",
            "Проверка требует, чтобы использовался индекс с предикатом (indpred), а не полный "
            "индекс по created_at.",
        ],
        "starter": "-- Частичный индекс для одного статуса\n",
        "reference": (
            "SELECT id, customer_id, total_amount, created_at\n"
            "FROM orders\n"
            "WHERE status = 'pending'\n"
            "ORDER BY created_at DESC\n"
            "LIMIT 50"
        ),
        "checks": {
            "require_index_used": True,
            "require_partial": True,
            "required_table": "orders",
            "max_ms": 10,
        },
    },
    {
        "id": "t04",
        "title": "Порядок колонок в составном индексе",
        "level": 2,
        "kind": "index",
        "tags": ["composite", "column order"],
        "scenario": (
            "Клиентский сервис ищет последние оплаченные заказы конкретного клиента: "
            "фильтр по customer_id и status, сортировка по дате."
        ),
        "goal": (
            "Создайте составной индекс с правильным порядком колонок, чтобы и фильтр, "
            "и сортировка использовали один индекс."
        ),
        "hints": [
            "Порядок колонок: сначала равенства (customer_id, status), затем колонка "
            "сортировки created_at.",
            "Пример: CREATE INDEX ... ON orders (customer_id, status, created_at DESC);",
            "Индекс (created_at, customer_id, status) для этого запроса почти бесполезен: "
            "сортировка в начале ломает фильтр по клиенту.",
        ],
        "starter": "-- Составной индекс: сначала равенства, потом сортировка\n",
        "reference": (
            "SELECT id, total_amount, created_at\n"
            "FROM orders\n"
            "WHERE customer_id = 12345 AND status = 'paid'\n"
            "ORDER BY created_at DESC\n"
            "LIMIT 20"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "orders",
            "required_key_columns": ["customer_id", "status", "created_at"],
            "max_ms": 15,
        },
    },
    {
        "id": "t05",
        "title": "Поиск по подстроке: GIN и триграммы",
        "level": 3,
        "kind": "index",
        "tags": ["GIN", "pg_trgm", "ILIKE"],
        "scenario": (
            "Поиск товара по фрагменту названия без учёта регистра: "
            "ILIKE '%aurora 0048%'. Обычный B-tree такой шаблон не обслуживает."
        ),
        "goal": (
            "Создайте GIN-индекс триграмм на products.name; запрос должен использовать его "
            "и уложиться в 20 мс."
        ),
        "hints": [
            "Расширение pg_trgm уже установлено. GIN-индекс с классом gin_trgm_ops "
            "поддерживает ILIKE с ведущим процентом.",
            "Пример: CREATE INDEX ... ON products USING gin (name gin_trgm_ops);",
            "Проверка смотрит, что использованный индекс имеет метод gin и построен на products.",
        ],
        "starter": "-- GIN-индекс триграмм для поиска по подстроке\n",
        "reference": (
            "SELECT id, name, price\n"
            "FROM products\n"
            "WHERE name ILIKE '%aurora 0048%'\n"
            "LIMIT 50"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "products",
            "required_method": "gin",
            "max_ms": 20,
        },
    },
    {
        "id": "t06",
        "title": "Индекс по выражению: lower(email)",
        "level": 2,
        "kind": "index",
        "tags": ["expression index", "lower()"],
        "scenario": (
            "Форма входа ищет клиента по email без учёта регистра: lower(email) = ... . "
            "Уникальный индекс по email здесь не подходит, потому что выражение в запросе другое."
        ),
        "goal": "Создайте индекс по выражению lower(email), чтобы поиск шёл по индексу.",
        "hints": [
            "Индекс должен повторять выражение из запроса: lower(email), а не просто email.",
            "Пример: CREATE INDEX ... ON customers (lower(email));",
            "Planning time может быть больше execution time — это нормально для точечного поиска.",
        ],
        "starter": "-- Индекс по выражению\n",
        "reference": (
            "SELECT id, full_name\n"
            "FROM customers\n"
            "WHERE lower(email) = 'user4242@example.com'"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "customers",
            "definition_must_contain": ["lower"],
            "max_ms": 10,
        },
    },
    {
        "id": "t07",
        "title": "BRIN: диапазон по 9 млн событий",
        "level": 3,
        "kind": "index",
        "tags": ["BRIN", "correlation", "big table"],
        "scenario": (
            "События пишутся 9 млн строк за 83 дня, created_at растёт вместе с id. "
            "Нужен отчёт за неделю: created_at >= ... AND created_at < ... ."
        ),
        "goal": (
            "Создайте BRIN-индекс на events.created_at и добейтесь, чтобы недельный диапазон "
            "читался через него."
        ),
        "hints": [
            "B-tree по 9 млн строк займёт сотни мегабайт. BRIN хранит min/max по диапазонам "
            "страниц и для коррелированных данных в разы компактнее.",
            "Пример: CREATE INDEX ... ON events USING brin (created_at) WITH (pages_per_range = 32);",
            "Проверка требует именно BRIN на events: B-tree тоже ускорит запрос, но не даст "
            "урока про размер индекса.",
        ],
        "starter": "-- BRIN-индекс для диапазона по времени\n",
        "reference": (
            "SELECT count(*) AS events, sum(amount) AS total\n"
            "FROM events\n"
            "WHERE created_at >= '2026-10-01' AND created_at < '2026-10-08'"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "events",
            "required_method": "brin",
            "max_ms": 900,
        },
    },
    {
        "id": "t08",
        "title": "B-tree против BRIN: последние 20 событий",
        "level": 3,
        "kind": "index",
        "tags": ["B-tree", "ORDER BY", "trade-off"],
        "scenario": (
            "Лента показывает 20 последних событий: ORDER BY created_at DESC LIMIT 20. "
            "BRIN из прошлой задачи помогает диапазонам, но не умеет отдавать порядок."
        ),
        "goal": (
            "Создайте B-tree по events.created_at и получите выборку без сортировки всей "
            "таблицы, быстрее 15 мс."
        ),
        "hints": [
            "Для ORDER BY ... LIMIT нужен индекс, который хранит данные в нужном порядке.",
            "Пример: CREATE INDEX ... ON events (created_at DESC);",
            "Сравните размер B-tree и BRIN в панели «Схема БД» — это и есть компромисс "
            "между скоростью и размером.",
        ],
        "starter": "-- B-tree для сортировки и LIMIT\n",
        "reference": (
            "SELECT id, event_type, created_at\n"
            "FROM events\n"
            "ORDER BY created_at DESC\n"
            "LIMIT 20"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "events",
            "required_method": "btree",
            "max_ms": 15,
        },
    },
    {
        "id": "t09",
        "title": "Индекс под JOIN: позиции заказа",
        "level": 2,
        "kind": "index",
        "tags": ["JOIN", "nested loop", "FK"],
        "scenario": (
            "Страница заказа загружает его позиции и названия товаров. Сейчас order_items "
            "(5 млн строк) читается целиком, хотя нужны 4 строки."
        ),
        "goal": (
            "Создайте индекс по order_items(order_id); JOIN должен использовать его "
            "и уложиться в 30 мс."
        ),
        "hints": [
            "Фильтр WHERE oi.order_id = ... — индекс нужен именно по order_id.",
            "Пример: CREATE INDEX ... ON order_items (order_id);",
            "После этого план станет Nested Loop: Index Scan по order_items + Index Scan "
            "по products через первичный ключ.",
        ],
        "starter": "-- Индекс по внешнему ключу для JOIN\n",
        "reference": (
            "SELECT p.name, oi.quantity, oi.unit_price\n"
            "FROM order_items oi\n"
            "JOIN products p ON p.id = oi.product_id\n"
            "WHERE oi.order_id = 424242"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "order_items",
            "required_key_columns": ["order_id"],
            "max_ms": 30,
        },
    },
    {
        "id": "t10",
        "title": "Почему индекс не используется",
        "level": 1,
        "kind": "quiz",
        "tags": ["selectivity", "planner"],
        "scenario": (
            "Представьте, что в orders создан индекс по status. Запрос ниже всё равно идёт "
            "последовательным сканированием:\n\n"
            "Seq Scan on orders  (cost=0.00..34750.00 rows=930000 width=45)\n"
            "  Filter: (status = 'paid'::text)\n"
            "  Rows Removed by Filter: 570000"
        ),
        "goal": "Выберите объяснение, которое соответствует тому, как работает планировщик.",
        "hints": [
            "Посмотрите на оценку rows в плане: 930 000 из 1 500 000. Какую долю таблицы "
            "придётся прочитать?",
            "Индекс выгоден, когда отбирается небольшая часть строк. При 62% строк дешевле "
            "прочитать страницы таблицы подряд.",
        ],
        "question": "Почему PostgreSQL выбрал Seq Scan, хотя индекс по status существует?",
        "options": [
            {
                "text": "status = 'paid' — около 62% строк; читать всю таблицу подряд дешевле, чем прыгать по индексу",
                "correct": True,
            },
            {"text": "Индекс повреждён — нужен REINDEX", "correct": False},
            {"text": "После вставок обязательно выполнить VACUUM FULL", "correct": False},
            {"text": "PostgreSQL не умеет использовать индексы для текстовых колонок", "correct": False},
        ],
        "explanation": (
            "Индекс даёт выигрыш при высокой селективности: когда нужно прочитать небольшую "
            "долю строк. Здесь под фильтр попадает ~62% таблицы, и последовательное чтение "
            "страниц дешевле случайных обращений к heap через индекс. Оценку селективности "
            "планировщик берёт из статистики (pg_stats), а увидеть её можно в EXPLAIN."
        ),
    },
    {
        "id": "t11",
        "title": "Hash-индекс: только точное равенство",
        "level": 2,
        "kind": "index",
        "tags": ["hash", "equality"],
        "scenario": (
            "Каталог ищет товар по точному названию. Названия уникальны, диапазоны и "
            "сортировка не нужны — только равенство."
        ),
        "goal": (
            "Создайте hash-индекс на products.name; запрос должен использовать его "
            "и уложиться в 5 мс."
        ),
        "hints": [
            "Hash-индекс хранит хеши значений и поддерживает только оператор =.",
            "Пример: CREATE INDEX ... ON products USING hash (name);",
            "Проверка требует, чтобы использованный индекс имел метод hash.",
        ],
        "starter": "-- Hash-индекс для точного равенства\n",
        "reference": (
            "SELECT id, name, price\n"
            "FROM products\n"
            "WHERE name = 'Кофемолка Nimbus 004242'"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "products",
            "required_method": "hash",
            "max_ms": 5,
        },
    },
    {
        "id": "t12",
        "title": "B-tree с text_pattern_ops: префикс LIKE",
        "level": 2,
        "kind": "index",
        "tags": ["B-tree", "text_pattern_ops", "LIKE"],
        "scenario": (
            "Поиск товаров по началу названия: name LIKE 'Смартфон Aurora 0042%'. "
            "База работает в локали en_US.utf8, поэтому обычный B-tree не умеет "
            "ускорять LIKE по префиксу."
        ),
        "goal": (
            "Создайте B-tree с классом text_pattern_ops на products.name; запрос должен "
            "использовать его и уложиться в 5 мс."
        ),
        "hints": [
            "Для LIKE 'prefix%' нужен B-tree с операторным классом text_pattern_ops.",
            "Пример: CREATE INDEX ... ON products (name text_pattern_ops);",
            "Проверка смотрит, что в определении использованного индекса есть text_pattern_ops.",
        ],
        "starter": "-- B-tree для префиксного LIKE\n",
        "reference": (
            "SELECT id, name, price\n"
            "FROM products\n"
            "WHERE name LIKE 'Смартфон Aurora 0042%'\n"
            "LIMIT 50"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "products",
            "required_method": "btree",
            "definition_must_contain": ["text_pattern_ops"],
            "max_ms": 5,
        },
    },
    {
        "id": "t13",
        "title": "GIN по JSONB: containment @>",
        "level": 3,
        "kind": "index",
        "tags": ["GIN", "jsonb", "containment"],
        "scenario": (
            "Характеристики товара лежат в jsonb. Нужно быстро считать товары, у которых "
            "одновременно несколько свойств: цвет, беспроводной режим и объём памяти."
        ),
        "goal": (
            "Создайте GIN-индекс на products.attributes; count-запрос должен использовать "
            "его и уложиться в 20 мс."
        ),
        "hints": [
            "GIN с классом jsonb_ops поддерживает оператор @> (containment).",
            "Пример: CREATE INDEX ... ON products USING gin (attributes);",
            "Индекс должен быть построен именно на колонке attributes.",
        ],
        "starter": "-- GIN-индекс для jsonb\n",
        "reference": (
            "SELECT count(*) AS products\n"
            "FROM products\n"
            "WHERE attributes @> '{\"color\": \"silver\", \"wireless\": true, \"memory\": 512}'"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "products",
            "required_method": "gin",
            "definition_must_contain": ["attributes"],
            "max_ms": 20,
        },
    },
    {
        "id": "t14",
        "title": "GIN и полнотекстовый поиск",
        "level": 3,
        "kind": "index",
        "tags": ["GIN", "tsvector", "full-text"],
        "scenario": (
            "Поиск клиентов по фамилии идёт через to_tsvector('simple', full_name) и "
            "plainto_tsquery. Нужно ускорить его индексом по выражению."
        ),
        "goal": (
            "Создайте GIN-индекс по выражению to_tsvector('simple', full_name); "
            "count-запрос должен уложиться в 20 мс."
        ),
        "hints": [
            "Индекс должен повторять выражение из запроса вместе с конфигурацией simple.",
            "Пример: CREATE INDEX ... ON customers USING gin (to_tsvector('simple', full_name));",
            "Проверка требует метод gin и to_tsvector в определении использованного индекса.",
        ],
        "starter": "-- GIN для полнотекстового поиска\n",
        "reference": (
            "SELECT count(*) AS customers\n"
            "FROM customers\n"
            "WHERE to_tsvector('simple', full_name) @@ plainto_tsquery('simple', 'Иванов')"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "customers",
            "required_method": "gin",
            "definition_must_contain": ["to_tsvector"],
            "max_ms": 20,
        },
    },
    {
        "id": "t15",
        "title": "GiST для диапазонов: пересечение броней",
        "level": 3,
        "kind": "index",
        "tags": ["GiST", "range", "overlap"],
        "scenario": (
            "Бронирования хранят период в tstzrange. Нужно посчитать брони, которые "
            "пересекаются с двухчасовым окном конкретного дня."
        ),
        "goal": (
            "Создайте GiST-индекс на reservations.booking_period; count-запрос должен "
            "использовать его и уложиться в 10 мс."
        ),
        "hints": [
            "Для оператора пересечения && по диапазону нужен GiST-индекс.",
            "Пример: CREATE INDEX ... ON reservations USING gist (booking_period);",
            "B-tree не умеет искать пересечение диапазонов — он сравнивает только границы.",
        ],
        "starter": "-- GiST-индекс для диапазона\n",
        "reference": (
            "SELECT count(*) AS reservations\n"
            "FROM reservations\n"
            "WHERE booking_period && tstzrange('2026-11-01 10:00', '2026-11-01 12:00')"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "reservations",
            "required_method": "gist",
            "max_ms": 10,
        },
    },
    {
        "id": "t16",
        "title": "SP-GiST для IP-подсетей",
        "level": 3,
        "kind": "index",
        "tags": ["SP-GiST", "inet", "subnet"],
        "scenario": (
            "Часть клиентов ходит из подсети 10.42.0.0/16. Нужно посчитать их по "
            "оператору вхождения в подсеть <<."
        ),
        "goal": (
            "Создайте SP-GiST-индекс на customers.last_ip; count-запрос должен "
            "уложиться в 10 мс."
        ),
        "hints": [
            "Для inet подходит SP-GiST с операторным классом inet_ops.",
            "Пример: CREATE INDEX ... ON customers USING spgist (last_ip);",
            "SP-GiST хранит данные в виде дерева и хорошо работает с подсетями.",
        ],
        "starter": "-- SP-GiST для inet\n",
        "reference": (
            "SELECT count(*) AS customers\n"
            "FROM customers\n"
            "WHERE last_ip << '10.42.0.0/16'"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "customers",
            "required_method": "spgist",
            "max_ms": 10,
        },
    },
    {
        "id": "t17",
        "title": "Bloom: равенства по нескольким колонкам",
        "level": 3,
        "kind": "index",
        "tags": ["bloom", "equality", "extension"],
        "scenario": (
            "Нужно быстро находить заказы по паре customer_id и status. Составного "
            "B-tree нет, а bloom подходит для произвольных комбинаций равенств."
        ),
        "goal": (
            "Создайте bloom-индекс на orders(customer_id, status); запрос должен "
            "использовать его и уложиться в 25 мс."
        ),
        "hints": [
            "Расширение bloom уже установлено. Bloom-индекс поддерживает только равенство.",
            "Пример: CREATE INDEX ... ON orders USING bloom (customer_id, status);",
            "Проверка выполняется с random_page_cost = 1.1 (SSD): при дефолтном 4 "
            "планировщик часто предпочитает Seq Scan из-за оценки стоимости bloom.",
        ],
        "starter": "-- Bloom-индекс для комбинации равенств\n",
        "reference": (
            "SELECT id, status, total_amount\n"
            "FROM orders\n"
            "WHERE customer_id = 777 AND status = 'paid'\n"
            "LIMIT 50"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "orders",
            "required_method": "bloom",
            "max_ms": 25,
            "planner_settings": {"random_page_cost": "1.1"},
        },
    },
    {
        "id": "t18",
        "title": "GIN по массивам: теги товара",
        "level": 3,
        "kind": "index",
        "tags": ["GIN", "array", "containment"],
        "scenario": (
            "Теги товара хранятся в text[]. Нужно посчитать товары, у которых есть "
            "все три заданных тега одновременно."
        ),
        "goal": (
            "Создайте GIN-индекс на products.tags; count-запрос должен использовать "
            "его и уложиться в 10 мс."
        ),
        "hints": [
            "GIN поддерживает оператор @> для массивов.",
            "Пример: CREATE INDEX ... ON products USING gin (tags);",
            "Проверка требует метод gin и индекс именно на колонке tags.",
        ],
        "starter": "-- GIN-индекс для массива тегов\n",
        "reference": (
            "SELECT count(*) AS products\n"
            "FROM products\n"
            "WHERE tags @> ARRAY['premium', 'travel', 'black']"
        ),
        "checks": {
            "require_index_used": True,
            "required_table": "products",
            "required_method": "gin",
            "definition_must_contain": ["tags"],
            "max_ms": 10,
        },
    },
    {
        "id": "t19",
        "title": "Какой индекс для диапазона",
        "level": 2,
        "kind": "quiz",
        "tags": ["index types", "range"],
        "scenario": (
            "Есть таблица бронирований с колонкой booking_period tstzrange. Запрос "
            "ищет пересечения: WHERE booking_period && tstzrange(...)."
        ),
        "goal": "Выберите тип индекса, который поддерживает пересечение диапазонов.",
        "hints": [
            "B-tree сравнивает скалярные значения, а не проверяет пересечение интервалов.",
            "GiST умеет работать с диапазонами и оператором &&.",
        ],
        "question": "Какой индекс выбрать для поиска пересекающихся диапазонов?",
        "options": [
            {"text": "GiST — поддерживает оператор пересечения диапазонов &&", "correct": True},
            {"text": "Hash — хранит хеши и умеет пересекать диапазоны", "correct": False},
            {"text": "B-tree — достаточно обычного индекса по обеим границам", "correct": False},
            {"text": "BRIN — всегда заменяет GiST для диапазонов", "correct": False},
        ],
        "explanation": (
            "Для диапазонных типов PostgreSQL использует GiST: он поддерживает && "
            "(пересечение), @> (содержит) и соседние операторы. B-tree умеет сравнивать "
            "границы, но не искать пересечение, а BRIN хранит только min/max по страницам "
            "и не даёт точного ответа о пересечении."
        ),
    },
    {
        "id": "t20",
        "title": "Bloom и оценка стоимости",
        "level": 3,
        "kind": "quiz",
        "tags": ["bloom", "planner", "cost"],
        "scenario": (
            "Bloom-индекс на orders(customer_id, status) занимает 23 МБ. С ним запрос "
            "выполняется за ~10 мс, Seq Scan — за ~20 мс. При этом планировщик по "
            "умолчанию выбирает Seq Scan."
        ),
        "goal": "Объясните, почему так происходит и когда bloom всё-таки выигрывает.",
        "hints": [
            "Сравните cost у Bitmap Index Scan с bloom и у Seq Scan в EXPLAIN.",
            "Bloom-скан требует случайных чтений, а random_page_cost по умолчанию равен 4.",
        ],
        "question": "Почему bloom-индекс может проигрывать Seq Scan по оценке стоимости?",
        "options": [
            {
                "text": "Оценка bloom-скана при random_page_cost=4 выше Seq Scan; на SSD с random_page_cost=1.1 он выигрывает",
                "correct": True,
            },
            {"text": "Bloom не поддерживает оператор равенства", "correct": False},
            {"text": "Bloom работает только с текстовыми колонками", "correct": False},
            {"text": "После создания bloom-индекса обязателен REINDEX", "correct": False},
        ],
        "explanation": (
            "Bloom — вероятностная структура: она может вернуть ложные совпадения, а "
            "планировщик оценивает её bitmap-скан через стоимость случайных страниц. При "
            "random_page_cost=4 оценка часто оказывается выше последовательного чтения, "
            "хотя фактически bloom быстрее. На SSD random_page_cost=1.1 отражает реальность "
            "лучше, и планировщик выбирает bloom. Поэтому bloom полезен для произвольных "
            "комбинаций равенств, но требует внимательной настройки cost-модели."
        ),
    },
]

# Решебник: отдаётся только по отдельному запросу, чтобы решения не попадали
# в стартовый список заданий.
SOLUTIONS = {
    "t01": {
        "sql": (
            "CREATE INDEX idx_orders_customer_created "
            "ON orders (customer_id, created_at DESC);"
        ),
        "note": (
            "Индекс начинается с customer_id: планировщик находит строки клиента, "
            "не читая всю таблицу. created_at DESC поддерживает сортировку. На малом "
            "числе строк план может выглядеть как Bitmap Index Scan + Sort — это нормально."
        ),
    },
    "t02": {
        "sql": (
            "CREATE INDEX idx_orders_cover ON orders (customer_id) "
            "INCLUDE (status, total_amount);"
        ),
        "note": (
            "INCLUDE добавляет status и total_amount в лист индекса. Запросу больше не "
            "нужен heap, поэтому появляется Index Only Scan. Если мешает ранее созданный "
            "индекс, нажмите «Сбросить индексы» и создайте только этот."
        ),
    },
    "t03": {
        "sql": (
            "CREATE INDEX idx_orders_pending ON orders (created_at DESC) "
            "WHERE status = 'pending';"
        ),
        "note": (
            "Предикат WHERE оставляет в индексе только ~5% строк. Планировщик использует "
            "частичный индекс, когда запрос содержит тот же фильтр status = 'pending'."
        ),
    },
    "t04": {
        "sql": (
            "CREATE INDEX idx_orders_cust_status_created "
            "ON orders (customer_id, status, created_at DESC);"
        ),
        "note": (
            "Порядок ключей: сначала равенства (customer_id, status), затем сортировка "
            "created_at DESC. Один индекс закрывает и WHERE, и ORDER BY."
        ),
    },
    "t05": {
        "sql": (
            "CREATE INDEX idx_products_name_trgm "
            "ON products USING gin (name gin_trgm_ops);"
        ),
        "note": (
            "GIN с классом gin_trgm_ops индексирует триграммы и поддерживает ILIKE "
            "с ведущим процентом. Обычный B-tree такой шаблон обслуживать не умеет."
        ),
    },
    "t06": {
        "sql": "CREATE INDEX idx_customers_lower_email ON customers (lower(email));",
        "note": (
            "Индекс должен повторять выражение из запроса. lower(email) в индексе и "
            "lower(email) в WHERE — одно и то же выражение, поэтому планировщик его использует."
        ),
    },
    "t07": {
        "sql": (
            "CREATE INDEX idx_events_created_brin ON events USING brin (created_at) "
            "WITH (pages_per_range = 32);"
        ),
        "note": (
            "BRIN хранит min/max по диапазонам страниц. При коррелированном created_at "
            "недельный диапазон отсекает почти всё, а индекс занимает сотни килобайт "
            "вместо сотен мегабайт."
        ),
    },
    "t08": {
        "sql": "CREATE INDEX idx_events_created_btree ON events (created_at DESC);",
        "note": (
            "B-tree хранит ключи по порядку. Для ORDER BY created_at DESC LIMIT 20 "
            "планировщик читает 20 записей с конца индекса и не сортирует 9 млн строк. "
            "BRIN такой порядок отдавать не умеет."
        ),
    },
    "t09": {
        "sql": "CREATE INDEX idx_order_items_order ON order_items (order_id);",
        "note": (
            "Индекс по order_id превращает Seq Scan 5 млн строк в Index Scan нескольких "
            "строк; products подтягивается по первичному ключу через Nested Loop."
        ),
    },
    "t11": {
        "sql": "CREATE INDEX idx_products_name_hash ON products USING hash (name);",
        "note": (
            "Hash хранит только хеши значений и ускоряет равенство (name = ...). "
            "Для диапазонов, LIKE и ORDER BY он не подходит — там нужен B-tree."
        ),
    },
    "t12": {
        "sql": "CREATE INDEX idx_products_name_pattern ON products (name text_pattern_ops);",
        "note": (
            "text_pattern_ops сравнивает строки побайтно и позволяет использовать B-tree "
            "для LIKE 'prefix%' в не-C локали. Обычный B-tree с en_US.utf8 такой префикс "
            "не оптимизирует."
        ),
    },
    "t13": {
        "sql": "CREATE INDEX idx_products_attributes ON products USING gin (attributes);",
        "note": (
            "GIN по jsonb поддерживает containment @>: индекс находит документы, "
            "содержащие заданный набор ключей и значений. Для точечных запросов по одному "
            "ключу чаще используют jsonb_path_ops, но для @> достаточно jsonb_ops."
        ),
    },
    "t14": {
        "sql": (
            "CREATE INDEX idx_customers_name_fts "
            "ON customers USING gin (to_tsvector('simple', full_name));"
        ),
        "note": (
            "Индекс по выражению должен повторять to_tsvector вместе с конфигурацией simple "
            "из запроса. GIN хранит лексемы и быстро отбирает документы по tsquery."
        ),
    },
    "t15": {
        "sql": "CREATE INDEX idx_reservations_period ON reservations USING gist (booking_period);",
        "note": (
            "GiST поддерживает оператор пересечения && для диапазонов. B-tree умеет "
            "сравнивать границы, но не искать пересечение интервалов."
        ),
    },
    "t16": {
        "sql": "CREATE INDEX idx_customers_last_ip ON customers USING spgist (last_ip);",
        "note": (
            "SP-GiST с inet_ops хранит IP в виде дерева и поддерживает вхождение в подсеть "
            "оператором <<. Для равенства подошёл бы и B-tree, но для подсетей нужен SP-GiST."
        ),
    },
    "t17": {
        "sql": "CREATE INDEX idx_orders_bloom ON orders USING bloom (customer_id, status);",
        "note": (
            "Bloom поддерживает произвольные комбинации равенств и занимает меньше места, "
            "чем несколько B-tree. Проверка идёт с random_page_cost = 1.1: при дефолтном 4 "
            "планировщик часто выбирает Seq Scan, хотя bloom-скан быстрее."
        ),
    },
    "t18": {
        "sql": "CREATE INDEX idx_products_tags ON products USING gin (tags);",
        "note": (
            "GIN поддерживает containment @> для массивов: индекс находит строки, где есть "
            "все перечисленные теги. Для одного тега можно было бы обойтись и B-tree, но для "
            "комбинаций GIN удобнее."
        ),
    },
}

PUBLIC_FIELDS = (
    "id", "title", "level", "kind", "tags", "scenario", "goal", "hints", "starter", "reference",
)

# Порядок в интерфейсе: квиз про селективность идёт сразу после первого индекса.
TASK_ORDER = [
    "t01", "t10",
    "t02", "t03", "t04", "t06", "t09", "t11", "t12", "t19",
    "t05", "t07", "t08", "t13", "t14", "t15", "t16", "t17", "t18", "t20",
]


def public_tasks():
    result = []
    order = {task_id: index for index, task_id in enumerate(TASK_ORDER)}
    for task in sorted(TASKS, key=lambda item: order.get(item["id"], 999)):
        item = {key: task[key] for key in PUBLIC_FIELDS if key in task}
        if task["kind"] == "quiz":
            item["question"] = task["question"]
            item["options"] = [{"text": option["text"]} for option in task["options"]]
        result.append(item)
    return result


def get_task(task_id: str):
    return next((task for task in TASKS if task["id"] == task_id), None)
