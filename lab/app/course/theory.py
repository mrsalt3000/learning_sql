"""Теория курса: 16 модулей, глоссарий и антипаттерны."""

from __future__ import annotations

from html import escape
from typing import Any

from .content import ANTIPATTERNS, GLOSSARY, MODULES


def code(sql: str) -> str:
    return f'<pre><code class="language-sql">{escape(sql.strip())}</code></pre>'


def _page(module: dict[str, Any], goals: list[str], prerequisites: list[str],
          sections: list[tuple[str, str]], postgres: str, mistakes: list[str],
          checklist: list[str], next_step: str) -> dict[str, Any]:
    return {
        "slug": module["slug"],
        "module": module["n"],
        "level": module["level"],
        "title": module["title"],
        "kicker": f"Модуль {module['n']} · {module['level'].capitalize()}",
        "summary": module["summary"],
        "read": f"{max(6, len(sections) * 3)} мин",
        "topics": module["topics"],
        "goals": goals,
        "prerequisites": prerequisites,
        "sections": sections,
        "postgres": postgres,
        "mistakes": mistakes,
        "checklist": checklist,
        "next_step": next_step,
    }


THEORY_PAGES: list[dict[str, Any]] = [
    _page(
        MODULES[0],
        ["Читать данные из одной таблицы и выбирать нужные столбцы.",
         "Понимать логический порядок выполнения запроса.",
         "Сортировать результат стабильно и ограничивать выборку."],
        ["Нет: это входной модуль."],
        [
            ("Отношение, строка, столбец", (
                "<p>Таблица — это отношение с фиксированным набором столбцов. Строка — один факт: "
                "клиент, заказ, товар. Первичный ключ отличает строки, внешний ключ связывает таблицы. "
                "Запрос не «ходит по файлу», а описывает результат: какие строки и столбцы нужны.</p>"
                "<p>Логический порядок обработки: <code>FROM</code> → <code>WHERE</code> → "
                "<code>GROUP BY</code> → <code>HAVING</code> → <code>SELECT</code> → "
                "<code>ORDER BY</code> → <code>LIMIT</code>. Поэтому псевдоним из <code>SELECT</code> "
                "нельзя использовать в <code>WHERE</code>, но можно в <code>ORDER BY</code>.</p>"
            )),
            ("Типы, которые важно различать", (
                "<ul>"
                "<li><code>integer</code>/<code>bigint</code> — целые; <code>bigint</code> для ключей, "
                "которые могут перерасти 2 млрд.</li>"
                "<li><code>numeric(p,s)</code> — точные деньги; <code>float</code> для денег не используют.</li>"
                "<li><code>text</code> — строка без искусственного лимита; <code>varchar(n)</code> только "
                "если длина — бизнес-требование.</li>"
                "<li><code>date</code> — календарный день, <code>timestamptz</code> — момент времени.</li>"
                "<li><code>jsonb</code> и массивы — гибкие структуры, но не замена связям.</li>"
                "</ul>"
            )),
            ("SELECT, псевдонимы, ORDER BY, LIMIT", code(
                "SELECT id, full_name, created_at::date AS registered_on\n"
                "FROM ecommerce.customers\n"
                "WHERE is_active\n"
                "ORDER BY created_at DESC, id DESC\n"
                "LIMIT 10;"
            )),
            ("Почему в сортировке нужен второй ключ", (
                "<p><code>ORDER BY created_at DESC</code> не задаёт порядок между строками с одинаковым "
                "временем. Добавление <code>id</code> делает порядок детерминированным — это важно для "
                "пагинации и тестов. <code>LIMIT</code> без <code>ORDER BY</code> возвращает произвольные "
                "строки, даже если сегодня они выглядят стабильно.</p>"
            )),
        ],
        ("В PostgreSQL <code>timestamptz</code> хранит момент в UTC и показывает его в часовом поясе сессии. "
         "Для курса сессия работает в UTC. <code>LIMIT</code> применяется после сортировки; "
         "<code>OFFSET</code> не делает страницы стабильными."),
        ["Выбирать <code>*</code> в отчёте, где нужен фиксированный контракт столбцов.",
         "Сортировать только по неуникальному столбцу и ждать стабильных страниц.",
         "Хранить деньги в <code>float</code>.",
         "Использовать <code>varchar(255)</code> без требования к длине."],
        ["Могу объяснить логический порядок выполнения запроса.",
         "Пишу явный список столбцов и стабильный ORDER BY.",
         "Различаю date и timestamptz, numeric и float."],
        "Модуль 2: фильтрация, NULL и трёхзначная логика.",
    ),
    _page(
        MODULES[1],
        ["Строить предикаты с учётом NULL.", "Работать со строками и датами.",
         "Выбирать DISTINCT осознанно и делать стабильную пагинацию."],
        ["Модуль 1."],
        [
            ("NULL — это не значение", (
                "<p><code>NULL</code> означает «неизвестно». Сравнение <code>col = NULL</code> даёт "
                "<code>NULL</code>, а не <code>true</code>. В <code>WHERE</code> остаются только строки, "
                "для которых предикат истинен; <code>NULL</code> и <code>false</code> отбрасываются.</p>"
                "<p><code>AND</code>/<code>OR</code> работают по трёхзначной логике: "
                "<code>false AND NULL = false</code>, <code>true OR NULL = true</code>, "
                "остальные комбинации дают <code>NULL</code>. Поэтому <code>NOT IN</code> со списком, "
                "где есть NULL, не возвращает строк.</p>"
            )),
            ("Инструменты для NULL", code(
                "SELECT id, COALESCE(last_ip::text, 'нет данных') AS last_ip\n"
                "FROM ecommerce.customers\n"
                "WHERE last_ip IS NULL;\n\n"
                "SELECT NULLIF(country, 'RU') AS not_ru\n"
                "FROM ecommerce.customers\n"
                "LIMIT 5;"
            )),
            ("Строки и даты", (
                "<p><code>LIKE</code> чувствителен к регистру, <code>ILIKE</code> — нет. "
                "Для дат используйте полуоткрытые интервалы <code>[start, end)</code>: "
                "<code>created_at &gt;= '2025-01-01' AND created_at &lt; '2025-02-01'</code>. "
                "Так не теряется последняя секунда дня и не зависит от точности типа.</p>"
            ), code(
                "SELECT id, created_at\n"
                "FROM ecommerce.orders\n"
                "WHERE created_at >= '2025-01-01'\n"
                "  AND created_at <  '2025-02-01'\n"
                "ORDER BY created_at, id;"
            )),
            ("DISTINCT и пагинация", (
                "<p><code>DISTINCT</code> убирает одинаковые строки результата. Если строк стало меньше, "
                "чем ожидалось, сначала проверьте JOIN: часто проблема не в дубликатах, а в неверной "
                "гранулярности. Глубокий <code>OFFSET</code> читает и выбрасывает все предыдущие строки; "
                "keyset-пагинация идёт по паре <code>(created_at, id)</code>.</p>"
            ), code(
                "SELECT id, created_at\n"
                "FROM ecommerce.orders\n"
                "WHERE (created_at, id) < ('2025-06-01 12:00+00', 120)\n"
                "ORDER BY created_at DESC, id DESC\n"
                "LIMIT 20;"
            )),
        ],
        ("<code>IS DISTINCT FROM</code> сравнивает значения и корректно обрабатывает NULL. "
         "<code>date_trunc('month', timestamptz)</code> зависит от часового пояса сессии; для "
         "календарных отчётов фиксируйте зону явно."),
        ["<code>WHERE col = NULL</code> вместо <code>IS NULL</code>.",
         "<code>NOT IN</code> с подзапросом, который может вернуть NULL.",
         "<code>BETWEEN</code> по timestamptz, теряющий границу дня.",
         "Пагинация через растущий OFFSET."],
        ["Объясняю, почему <code>NOT IN</code> ломается на NULL.",
         "Пишу полуоткрытые интервалы дат.",
         "Отличаю DISTINCT от исправления JOIN."],
        "Модуль 3: агрегации и JOIN.",
    ),
    _page(
        MODULES[2],
        ["Считать агрегаты по группам.", "Соединять таблицы без размножения строк.",
         "Понимать разницу между WHERE и HAVING."],
        ["Модули 1–2."],
        [
            ("GROUP BY и HAVING", (
                "<p><code>GROUP BY</code> схлопывает строки в группы. В <code>SELECT</code> можно "
                "использовать только группирующие столбцы и агрегаты. <code>WHERE</code> фильтрует "
                "строки до группировки, <code>HAVING</code> — группы после.</p>"
            ), code(
                "SELECT status, count(*) AS orders, round(sum(total_amount), 2) AS revenue\n"
                "FROM ecommerce.orders\n"
                "GROUP BY status\n"
                "HAVING count(*) >= 10\n"
                "ORDER BY revenue DESC;"
            )),
            ("JOIN и кардинальность", (
                "<p><code>INNER JOIN</code> оставляет совпадения, <code>LEFT JOIN</code> — все строки "
                "левой таблицы. Условие на правую таблицу в <code>WHERE</code> превращает "
                "<code>LEFT JOIN</code> в <code>INNER</code>: строки без совпадения получают NULL и "
                "отбрасываются. Условие нужно ставить в <code>ON</code>, если хотите сохранить левую сторону.</p>"
                "<p>Перед JOIN зафиксируйте зерно: одна строка результата — это заказ, позиция или клиент? "
                "JOIN «заказ → позиции» размножает заказы; сумма по такой выборке считается неверно.</p>"
            ), code(
                "SELECT c.id, c.full_name, count(o.id) AS orders\n"
                "FROM ecommerce.customers c\n"
                "LEFT JOIN ecommerce.orders o ON o.customer_id = c.id\n"
                "GROUP BY c.id, c.full_name\n"
                "ORDER BY orders DESC, c.id;"
            )),
            ("M:N и двойной счёт", (
                "<p>Если товар связан с несколькими категориями, прямой JOIN к "
                "<code>product_categories</code> размножает выручку. Сначала агрегируйте позиции до "
                "уровня товара, затем соединяйте с категориями, либо считайте выручку через "
                "<code>EXISTS</code>, если нужна только принадлежность.</p>"
            )),
        ],
        ("<code>count(*)</code> считает строки, <code>count(col)</code> — не-NULL значения. "
         "Агрегаты с <code>FILTER (WHERE ...)</code> позволяют считать несколько метрик за один проход."),
        ["Суммировать деньги после JOIN, который размножил строки.",
         "Ставить условие правой таблицы в WHERE после LEFT JOIN.",
         "Использовать DISTINCT, чтобы скрыть размножение.",
         "Считать <code>count(col)</code>, ожидая количество строк."],
        ["Определяю зерно результата до написания JOIN.",
         "Проверяю суммы до и после JOIN.",
         "Использую HAVING для фильтра групп."],
        "Модуль 4: изменение данных и ограничения.",
    ),
    _page(
        MODULES[3],
        ["Менять данные предсказуемо и обратимо.", "Проектировать ограничения целостности.",
         "Писать простые подзапросы для проверки и DML."],
        ["Модули 1–3."],
        [
            ("Ограничения — часть модели", (
                "<p><code>PRIMARY KEY</code>, <code>UNIQUE</code>, <code>NOT NULL</code>, "
                "<code>CHECK</code>, <code>DEFAULT</code> и внешние ключи описывают допустимые состояния. "
                "Ограничение лучше проверки в приложении: оно действует для всех клиентов и при "
                "конкурентной записи.</p>"
            )),
            ("DML и RETURNING", code(
                "BEGIN;\n"
                "UPDATE ecommerce.products\n"
                "SET unit_price = unit_price * 1.05\n"
                "WHERE id = 42\n"
                "RETURNING id, unit_price;\n"
                "COMMIT;"
            )),
            ("Безопасное изменение", (
                "<p>Перед <code>UPDATE</code>/<code>DELETE</code> выполните тот же <code>WHERE</code> "
                "через <code>SELECT count(*)</code>, проверьте план и границы. Массовое изменение "
                "делайте батчами, а не одной транзакцией на миллион строк. <code>TRUNCATE</code> "
                "в PostgreSQL транзакционен, но берёт тяжёлую блокировку.</p>"
            )),
            ("Подзапросы для проверки", code(
                "SELECT id, total_amount\n"
                "FROM ecommerce.orders o\n"
                "WHERE total_amount > (\n"
                "    SELECT avg(total_amount) FROM ecommerce.orders\n"
                ")\n"
                "ORDER BY total_amount DESC;"
            )),
            ("Soft delete", (
                "<p>Физическое удаление не всегда допустимо: исторические отчёты должны видеть запись. "
                "Тогда добавляют <code>deleted_at timestamptz</code>, частичный индекс "
                "<code>WHERE deleted_at IS NULL</code> и правило, что обычные запросы фильтруют удалённые.</p>"
            )),
        ],
        ("<code>UPDATE ... FROM</code> и <code>DELETE ... USING</code> позволяют менять строки по "
         "связи. <code>ON CONFLICT</code> требует уникального ограничения или индекса. "
         "Последовательности не откатываются: <code>ROLLBACK</code> не возвращает пропущенный id."),
        ["UPDATE/DELETE без WHERE или с широким предикатом.",
         "Проверять изменение только на «нормальных» данных, без границ.",
         "Считать, что ROLLBACK отменяет внешние побочные эффекты.",
         "Добавлять ограничение без проверки существующих нарушений."],
        ["Пишу SELECT-предпросмотр перед DML.",
         "Оборачиваю изменение в транзакцию и проверяю RETURNING.",
         "Выбираю constraint, а не проверку только в приложении."],
        "Модуль 5: подзапросы, semi/anti-join и LATERAL.",
    ),
    _page(
        MODULES[4],
        ["Выбирать между JOIN, EXISTS и IN.", "Строить коррелированные запросы и LATERAL.",
         "Использовать операции множеств без неожиданной потери дубликатов."],
        ["Модули 1–4."],
        [
            ("Типы подзапросов", (
                "<p>Скалярный подзапрос возвращает одно значение, табличный — набор строк, "
                "коррелированный ссылается на внешний запрос. <code>EXISTS</code> — это semi-join: "
                "проверяет наличие строки и не размножает результат. <code>NOT EXISTS</code> — "
                "anti-join, безопасная замена <code>NOT IN</code> при NULL.</p>"
            ), code(
                "SELECT c.id, c.full_name\n"
                "FROM ecommerce.customers c\n"
                "WHERE EXISTS (\n"
                "    SELECT 1 FROM ecommerce.orders o\n"
                "    WHERE o.customer_id = c.id AND o.status = 'delivered'\n"
                ");"
            )),
            ("ANY/ALL и пустые множества", (
                "<p><code>x &gt; ALL (subquery)</code> истинно, только если истинно для всех строк; "
                "пустое множество даёт <code>true</code>. <code>ANY</code> по пустому множеству даёт "
                "<code>false</code>. NULL снова делает результат неопределённым.</p>"
            )),
            ("LATERAL", (
                "<p><code>LATERAL</code> позволяет правой части ссылаться на строку левой. Это способ "
                "сделать top-N по группам без оконной функции и коррелированный расчёт.</p>"
            ), code(
                "SELECT c.id, o.id AS last_order, o.total_amount\n"
                "FROM ecommerce.customers c\n"
                "LEFT JOIN LATERAL (\n"
                "    SELECT id, total_amount\n"
                "    FROM ecommerce.orders o\n"
                "    WHERE o.customer_id = c.id\n"
                "    ORDER BY created_at DESC, id DESC\n"
                "    LIMIT 1\n"
                ") o ON true\n"
                "ORDER BY c.id;"
            )),
            ("Операции множеств", code(
                "SELECT customer_id FROM ecommerce.orders WHERE status = 'paid'\n"
                "INTERSECT\n"
                "SELECT customer_id FROM ecommerce.orders WHERE status = 'refunded';"
            )),
        ],
        ("<code>UNION</code> убирает дубликаты и сортирует; <code>UNION ALL</code> дешевле и сохраняет "
         "повторы. <code>EXCEPT</code>/<code>INTERSECT</code> тоже убирают дубликаты; версии "
         "<code>ALL</code> доступны в PostgreSQL."),
        ["<code>NOT IN</code> с NULL вместо <code>NOT EXISTS</code>.",
         "Коррелированный подзапрос в SELECT, который выполняется для каждой строки без нужды.",
         "Ожидать порядок от <code>UNION</code> без <code>ORDER BY</code>.",
         "Использовать <code>LATERAL</code> без условия связи и получать декартово произведение."],
        ["Выбираю semi/anti-join осознанно.",
         "Проверяю NULL в подзапросе.",
         "Использую LATERAL для top-N по группам."],
        "Модуль 6: CTE и рекурсия.",
    ),
    _page(
        MODULES[5],
        ["Разбивать запрос на именованные шаги.", "Писать рекурсивные запросы по деревьям и графам.",
         "Защищаться от циклов и бесконечной рекурсии."],
        ["Модуль 5."],
        [
            ("CTE и материализация", (
                "<p><code>WITH</code> даёт имя подзапросу. С PostgreSQL 12 обычный CTE может быть "
                "встроен в основной запрос, а не материализован. <code>MATERIALIZED</code> заставляет "
                "посчитать один раз, <code>NOT MATERIALIZED</code> — встроить. Это влияет на план, "
                "поэтому «CTE всегда быстрее» — миф.</p>"
            ), code(
                "WITH paid AS (\n"
                "    SELECT customer_id, sum(total_amount) AS revenue\n"
                "    FROM ecommerce.orders\n"
                "    WHERE status IN ('paid', 'delivered')\n"
                "    GROUP BY customer_id\n"
                ")\n"
                "SELECT * FROM paid WHERE revenue > 10000 ORDER BY revenue DESC;"
            )),
            ("Рекурсивный CTE", (
                "<p>Структура: якорная часть, <code>UNION ALL</code>, рекурсивная часть. "
                "Рекурсивная часть видит только строки предыдущей итерации. Для дерева храните "
                "путь или глубину; для графа — массив посещённых узлов, иначе цикл зациклит запрос.</p>"
            ), code(
                "WITH RECURSIVE subtree AS (\n"
                "    SELECT id, name, parent_id, 1 AS depth, ARRAY[id] AS path\n"
                "    FROM ecommerce.categories WHERE parent_id IS NULL\n"
                "    UNION ALL\n"
                "    SELECT c.id, c.name, c.parent_id, s.depth + 1, s.path || c.id\n"
                "    FROM ecommerce.categories c\n"
                "    JOIN subtree s ON c.parent_id = s.id\n"
                "    WHERE NOT c.id = ANY(s.path)\n"
                ")\n"
                "SELECT * FROM subtree ORDER BY path;"
            )),
            ("SEARCH и CYCLE", (
                "<p>С PostgreSQL 14 можно не писать массив вручную: <code>SEARCH DEPTH FIRST BY id "
                "SET ordercol</code> и <code>CYCLE id SET is_cycle USING path</code>. "
                "Синтаксис делает намерение явным и уменьшает шанс ошибки.</p>"
            )),
        ],
        ("Рекурсивный CTE не может ссылаться на себя в нескольких местах рекурсивной части. "
         "Для больших графов следите за <code>work_mem</code> и промежуточным размером."),
        ["Ограничение глубины вместо защиты от цикла.",
         "Ожидание, что CTE всегда материализуется.",
         "Рекурсия по графу без стабильного порядка.",
         "Дубликаты из-за <code>UNION ALL</code> там, где нужен <code>UNION</code>."],
        ["Пишу якорь и рекурсивную часть отдельно.",
         "Добавляю path/cycle guard.",
         "Проверяю план CTE через EXPLAIN."],
        "Модуль 7: окна, JSONB и массивы.",
    ),
    _page(
        MODULES[6],
        ["Считать ранги, running totals и сдвиги.", "Работать с JSONB и массивами.",
         "Строить календарные ряды без пропусков."],
        ["Модули 5–6."],
        [
            ("Окно и фрейм", (
                "<p>Оконная функция считает по разделу, не схлопывая строки. "
                "<code>PARTITION BY</code> задаёт раздел, <code>ORDER BY</code> — порядок внутри, "
                "фрейм — какие строки видит функция. По умолчанию с <code>ORDER BY</code> фрейм "
                "<code>RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW</code>; для "
                "<code>LAST_VALUE</code> это частая ловушка.</p>"
            ), code(
                "SELECT customer_id, id, total_amount,\n"
                "       row_number() OVER (PARTITION BY customer_id ORDER BY created_at DESC, id DESC) AS rn,\n"
                "       sum(total_amount) OVER (PARTITION BY customer_id ORDER BY created_at, id) AS running\n"
                "FROM ecommerce.orders\n"
                "ORDER BY customer_id, rn;"
            )),
            ("LAG/LEAD и временные ряды", code(
                "WITH monthly AS (\n"
                "    SELECT date_trunc('month', created_at) AS month, sum(total_amount) AS revenue\n"
                "    FROM ecommerce.orders\n"
                "    GROUP BY 1\n"
                ")\n"
                "SELECT month, revenue,\n"
                "       lag(revenue) OVER (ORDER BY month) AS prev,\n"
                "       round(100.0 * (revenue - lag(revenue) OVER (ORDER BY month))\n"
                "             / nullif(lag(revenue) OVER (ORDER BY month), 0), 1) AS mom_pct\n"
                "FROM monthly ORDER BY month;"
            )),
            ("JSONB и массивы", (
                "<p><code>jsonb</code> хранит разобранный JSON и поддерживает операторы "
                "<code>-&gt;&gt;</code>, <code>#&gt;&gt;</code>, <code>@&gt;</code>, <code>?</code>. "
                "Массивы поддерживают <code>unnest</code>, <code>array_agg</code>, <code>&amp;&amp;</code>, "
                "<code>@&gt;</code>. JSONB удобен для необязательных атрибутов, но связи и инварианты "
                "лучше держать в обычных таблицах.</p>"
            ), code(
                "SELECT id, attributes->>'brand' AS brand, tags\n"
                "FROM ecommerce.products\n"
                "WHERE attributes @> '{\"color\": \"black\"}'::jsonb\n"
                "  AND tags && ARRAY['new', 'sale']\n"
                "ORDER BY id;"
            )),
            ("Календарь", code(
                "SELECT d::date AS day\n"
                "FROM generate_series('2025-01-01'::date, '2025-01-31'::date, interval '1 day') AS d;"
            )),
        ],
        ("JSONB не сохраняет порядок ключей и пробелы; <code>json</code> сохраняет текст. "
         "GIN-индекс по JSONB ускоряет containment, но не произвольные выражения. "
         "Сортировка текста зависит от collation; для точного порядка используйте <code>COLLATE \"C\"</code>."),
        ["<code>LAST_VALUE</code> без явного фрейма.",
         "Сравнение дат без учёта часового пояса.",
         "Хранение денег и связей в JSONB.",
         "Ожидание, что <code>jsonb</code> сохранит порядок ключей."],
        ["Задаю фрейм явно, когда он важен.",
         "Строю календарь через generate_series и LEFT JOIN.",
         "Использую GIN для JSONB осознанно."],
        "Модуль 8: транзакции, UPSERT и индексы.",
    ),
    _page(
        MODULES[7],
        ["Писать идемпотентные изменения.", "Понимать транзакции и блокировки на базовом уровне.",
         "Создавать view и индексы, читать EXPLAIN."],
        ["Модули 5–7."],
        [
            ("UPSERT и RETURNING", (
                "<p><code>INSERT ... ON CONFLICT (ключ) DO UPDATE</code> требует уникального "
                "ограничения или индекса. <code>RETURNING</code> возвращает изменённые строки, "
                "поэтому не нужен отдельный SELECT.</p>"
            ), code(
                "INSERT INTO ecommerce.inventory (product_id, quantity, reserved, updated_at)\n"
                "VALUES (1, 10, 0, now())\n"
                "ON CONFLICT (product_id) DO UPDATE\n"
                "SET quantity = ecommerce.inventory.quantity + EXCLUDED.quantity,\n"
                "    updated_at = now()\n"
                "RETURNING product_id, quantity;"
            )),
            ("Транзакции и изоляция", (
                "<p><code>BEGIN</code>/<code>COMMIT</code>/<code>ROLLBACK</code> задают границу "
                "атомарности. Read Committed — уровень по умолчанию: каждый оператор видит новый снимок. "
                "Repeatable Read держит один снимок транзакции. Serializable добавляет проверку "
                "сериализуемости и требует retry при ошибке.</p>"
            )),
            ("View и materialized view", code(
                "CREATE VIEW ecommerce.v_order_totals AS\n"
                "SELECT o.id, o.customer_id, sum(oi.quantity * oi.unit_price) AS items_total\n"
                "FROM ecommerce.orders o\n"
                "JOIN ecommerce.order_items oi ON oi.order_id = o.id\n"
                "GROUP BY o.id, o.customer_id;"
            )),
            ("Индексы и EXPLAIN", (
                "<p>B-tree подходит для равенства, диапазонов и сортировки. Составной индекс "
                "работает по префиксу; <code>INCLUDE</code> добавляет столбцы для Index Only Scan; "
                "частичный индекс уменьшает размер. <code>EXPLAIN</code> показывает оценку, "
                "<code>EXPLAIN ANALYZE</code> — фактические строки и время.</p>"
            ), code(
                "EXPLAIN (ANALYZE, BUFFERS)\n"
                "SELECT id, status, total_amount\n"
                "FROM ecommerce.orders\n"
                "WHERE customer_id = 7 AND status = 'paid'\n"
                "ORDER BY created_at DESC\n"
                "LIMIT 20;"
            )),
        ],
        ("<code>REFRESH MATERIALIZED VIEW CONCURRENTLY</code> требует уникального индекса и не "
         "блокирует читателей. Индекс может не использоваться из-за функции над столбцом, "
         "приведения типа или устаревшей статистики."),
        ["UPSERT без уникального ограничения.",
         "Долгая транзакция, держащая блокировки.",
         "Индекс «на всякий случай» без запроса-потребителя.",
         "Сравнение cost с миллисекундами."],
        ["Проверяю идемпотентность повторным запуском.",
         "Читаю EXPLAIN ANALYZE, а не только EXPLAIN.",
         "Обосновываю индекс конкретным запросом."],
        "Модуль 9: проектирование схем и ETL.",
    ),
    _page(
        MODULES[8],
        ["Проектировать нормализованную модель и историчность.", "Писать функции и триггеры.",
         "Строить идемпотентный ETL через staging и COPY."],
        ["Модули 1–8."],
        [
            ("Нормализация и ключи", (
                "<p>Нормализация убирает дублирование и аномалии обновления. Денормализация допустима "
                "ради конкретного чтения, но её цена — синхронизация. Ключи: суррогатный "
                "<code>bigint</code> или <code>uuid</code>; естественный ключ только если он "
                "действительно неизменяем. M:N решается таблицей связи с составным PK.</p>"
            )),
            ("Историчность", (
                "<p>SCD2 хранит версии с <code>valid_from</code>/<code>valid_to</code>. "
                "Интервалы не должны пересекаться; в PostgreSQL это выражается ограничением "
                "<code>EXCLUDE USING gist (employee_id WITH =, tstzrange(valid_from, valid_to) WITH &amp;&amp;)</code>. "
                "Soft delete и audit-колонки сохраняют историю, но требуют дисциплины в запросах.</p>"
            )),
            ("PL/pgSQL", code(
                "CREATE OR REPLACE FUNCTION hr.active_employees(on_date date)\n"
                "RETURNS TABLE (id integer, full_name text) LANGUAGE sql STABLE AS $$\n"
                "    SELECT e.id, e.full_name\n"
                "    FROM hr.employees e\n"
                "    WHERE e.hired_at <= on_date\n"
                "      AND (e.terminated_at IS NULL OR e.terminated_at > on_date);\n"
                "$$;"
            )),
            ("Триггеры", (
                "<p>Триггер — это побочный эффект внутри транзакции. Он уместен для аудита или "
                "поддержания инварианта, который нельзя выразить ограничением. Для бизнес-логики "
                "часто лучше явная процедура: триггеры труднее тестировать и отлаживать.</p>"
            )),
            ("ETL и COPY", (
                "<p>Загрузка идёт в staging-таблицу без тяжёлых ограничений, затем валидация и "
                "перенос в целевую таблицу. <code>COPY</code> быстрее построчных INSERT. "
                "Идемпотентность обеспечивается ключом пакета и <code>ON CONFLICT</code>; "
                "повторный запуск не должен удваивать данные.</p>"
            ), code(
                "COPY hr.time_entries_staging (employee_id, work_date, hours, project_id, entry_type)\n"
                "FROM '/data/time_entries.csv' WITH (FORMAT csv, HEADER true);"
            )),
        ],
        ("<code>GENERATED ALWAYS AS IDENTITY</code> предпочтительнее <code>serial</code>. "
         "Ограничения <code>EXCLUDE</code> требуют расширения <code>b-tree_gist</code> для "
         "скалярных типов и <code>gist</code>. <code>COPY</code> работает от имени сервера, "
         "поэтому путь к файлу должен быть доступен серверу."),
        ["Триггер на каждое действие вместо ограничения.",
         "ETL без ключа идемпотентности.",
         "Пересекающиеся интервалы истории.",
         "Денормализация без плана синхронизации."],
        ["Рисую ER и фиксирую инварианты.",
         "Проверяю повторный запуск ETL.",
         "Выбираю constraint, trigger или процедуру осознанно."],
        "Модуль 10: продуктовая аналитика.",
    ),
    _page(
        MODULES[9],
        ["Считать когорты, retention и воронку.", "Определять LTV/RFM и не смешивать метрики.",
         "Находить gaps and islands."],
        ["Модули 7–9."],
        [
            ("Когорта и retention", (
                "<p>Когорта — группа пользователей с общим признаком, чаще месяцем первой покупки. "
                "Retention — доля вернувшихся в период. Сначала определите: что считается активностью, "
                "какая дата квалифицирует, включаются ли возвраты и как считаются ненаблюдаемые периоды.</p>"
            ), code(
                "WITH first_order AS (\n"
                "    SELECT customer_id, date_trunc('month', min(created_at)) AS cohort\n"
                "    FROM ecommerce.orders\n"
                "    WHERE status IN ('paid', 'delivered')\n"
                "    GROUP BY customer_id\n"
                ")\n"
                "SELECT cohort, count(*) AS customers\n"
                "FROM first_order GROUP BY cohort ORDER BY cohort;"
            )),
            ("Воронка", (
                "<p>Воронка — последовательность событий с одним session_id. Важно не считать "
                "<code>checkout</code> без предшествующего <code>add_to_cart</code>, если бизнес "
                "требует именно последовательность. Оконные функции и <code>LAG</code> помогают "
                "проверить порядок.</p>"
            )),
            ("RFM, LTV, AOV", (
                "<ul>"
                "<li><strong>R</strong> — давность последней покупки, <strong>F</strong> — частота, "
                "<strong>M</strong> — сумма.</li>"
                "<li><strong>AOV</strong> — средний чек: выручка / число заказов.</li>"
                "<li><strong>LTV</strong> — не одна формула: валовая выручка, выручка после возвратов "
                "и маржинальный доход дают разные числа.</li>"
                "</ul>"
            )),
            ("MoM/YoY и gaps", (
                "<p>Для сравнения месяцев нужен полный календарь: <code>generate_series</code> + "
                "<code>LEFT JOIN</code>. Пропущенный месяц — это не ноль, а отсутствие наблюдения; "
                "решение должно быть явным. Gaps and islands ищут непрерывные интервалы через "
                "разность <code>row_number()</code> и даты.</p>"
            )),
        ],
        ("<code>date_trunc('month', timestamptz)</code> зависит от зоны сессии; для продуктовой "
         "аналитики фиксируйте зону. <code>FILTER</code> помогает считать несколько метрик одним "
         "запросом. Не сравнивайте retention разных когорт без учёта зрелости."),
        ["Не определён знаменатель retention.",
         "Возвраты и отмены не исключены из выручки.",
         "Пропуски календаря трактуются как нули.",
         "LTV считается без определения метрики."],
        ["Фиксирую гранулярность и определения до SQL.",
         "Строю полный календарь.",
         "Проверяю крайние даты и клиентов без заказов."],
        "Модуль 11: планы и индексы.",
    ),
    _page(
        MODULES[10],
        ["Читать план и находить узкое место.", "Обосновывать индексы и проверять статистику.",
         "Проектировать партиции и FTS."],
        ["Модули 8–10."],
        [
            ("План и стоимость", (
                "<p>Планировщик оценивает стоимость по статистике. <code>cost</code> — условная "
                "величина, не миллисекунды. <code>EXPLAIN ANALYZE</code> показывает фактические "
                "строки, loops, buffers и время. Ошибка оценки в 100 раз — повод обновить статистику "
                "или переписать предикат.</p>"
            ), code(
                "EXPLAIN (ANALYZE, BUFFERS, SETTINGS)\n"
                "SELECT o.id, o.total_amount\n"
                "FROM ecommerce.orders o\n"
                "WHERE o.customer_id = 7\n"
                "ORDER BY o.created_at DESC\n"
                "LIMIT 20;"
            )),
            ("Методы доступа и JOIN", (
                "<p>Seq Scan читает таблицу, Index Scan — индекс и heap, Index Only Scan — только индекс "
                "при visibility map, Bitmap — пакетно. Nested Loop хорош для малых выборок, Hash Join — "
                "для больших без индекса, Merge Join — для сортированных потоков.</p>"
            )),
            ("Индексы", (
                "<p>B-tree: равенство, диапазон, сортировка. Hash: только равенство. GIN: массивы, "
                "JSONB, полнотекст. GiST: диапазоны и геометрия. BRIN: большие коррелированные "
                "таблицы. SP-GiST: точечные и префиксные структуры. Индекс — компромисс: ускоряет "
                "чтение, замедляет запись и занимает место.</p>"
            )),
            ("FTS и партиционирование", code(
                "SELECT id, name\n"
                "FROM ecommerce.products\n"
                "WHERE to_tsvector('russian', name) @@ plainto_tsquery('russian', 'смартфон');"
            )),
            ("Pruning", (
                "<p>Партиционирование по дате помогает, только если фильтр по колонке партиции "
                "остаётся «сырым». <code>date_trunc('month', created_at) = ...</code> может отключить "
                "pruning; сравнение диапазоном <code>created_at &gt;= ... AND created_at &lt; ...</code> "
                "работает лучше.</p>"
            )),
        ],
        ("<code>pg_stat_statements</code> показывает совокупную стоимость запросов; "
         "<code>pg_stats</code> — гистограммы и корреляцию. <code>ANALYZE</code> обновляет статистику, "
         "<code>VACUUM</code> — видимость и место. Не путайте стоимость с временем."),
        ["Индекс «должен ускорить» без EXPLAIN до/после.",
         "Сравнение cost и milliseconds.",
         "Функция над колонкой в предикате без expression index.",
         "Партиции без фильтра по ключу."],
        ["Снимаю baseline и проверяю эквивалентность результата.",
         "Читаю buffers и actual rows.",
         "Обосновываю каждый индекс запросом."],
        "Модуль 12: изоляция и безопасность.",
    ),
    _page(
        MODULES[11],
        ["Выбирать уровень изоляции под аномалию.", "Управлять блокировками и очередями.",
         "Настраивать роли и RLS."],
        ["Модули 8–11."],
        [
            ("Уровни изоляции", (
                "<p>Read Committed: каждый оператор видит новый снимок, возможны non-repeatable read "
                "и phantom. Repeatable Read: один снимок на транзакцию, но возможны serialization "
                "аномалии записи. Serializable: проверка сериализуемости, при конфликте — ошибка "
                "<code>40001</code> и обязательный retry.</p>"
            )),
            ("Блокировки и дедлоки", (
                "<p>Дедлок возникает, когда транзакции захватывают ресурсы в разном порядке. "
                "Лечение — единый порядок захвата, короткие транзакции, <code>NOWAIT</code>/"
                "<code>SKIP LOCKED</code> там, где это уместно. PostgreSQL сам обнаруживает дедлок "
                "и завершает одну транзакцию.</p>"
            ), code(
                "BEGIN;\n"
                "SELECT id FROM fintech.transactions\n"
                "WHERE status = 'pending'\n"
                "ORDER BY id\n"
                "FOR UPDATE SKIP LOCKED\n"
                "LIMIT 10;\n"
                "COMMIT;"
            )),
            ("Очередь на SKIP LOCKED", (
                "<p>Классическая очередь: воркеры берут строки <code>FOR UPDATE SKIP LOCKED</code>, "
                "поэтому не ждут друг друга. Важно, чтобы порядок выборки был стабильным, а статус "
                "менялся в той же транзакции.</p>"
            )),
            ("Роли, GRANT и RLS", code(
                "CREATE ROLE analyst NOLOGIN;\n"
                "GRANT USAGE ON SCHEMA ecommerce TO analyst;\n"
                "GRANT SELECT ON ecommerce.orders TO analyst;\n\n"
                "ALTER TABLE ecommerce.orders ENABLE ROW LEVEL SECURITY;\n"
                "CREATE POLICY orders_owner ON ecommerce.orders\n"
                "    USING (customer_id = current_setting('app.customer_id')::int);"
            )),
        ],
        ("Владелец таблицы обходит RLS, если не включён <code>FORCE ROW LEVEL SECURITY</code>. "
         "Проверяйте политики под отдельной ролью. <code>search_path</code> должен быть явным, "
         "иначе возможна подмена объектов."),
        ["FOR UPDATE без порядка захвата.",
         "Проверка RLS только владельцем таблицы.",
         "Доверие search_path из пользовательского ввода.",
         "Отсутствие retry при Serializable."],
        ["Описываю аномалию и выбираю уровень изоляции.",
         "Проверяю очередь под двумя сессиями.",
         "Тестирую RLS под ограниченной ролью."],
        "Модуль 13: MVCC, vacuum и диагностика.",
    ),
    _page(
        MODULES[12],
        ["Объяснять видимость версий и bloat.", "Читать системные представления.",
         "Настраивать память и autovacuum по измерениям."],
        ["Модули 11–12."],
        [
            ("MVCC и видимость", (
                "<p>Каждая строка имеет <code>xmin</code> (создана) и <code>xmax</code> (удалена/обновлена). "
                "Транзакция видит версию по своему снимку. UPDATE создаёт новую версию, старая остаётся "
                "мёртвой до vacuum. Отсюда bloat и необходимость autovacuum.</p>"
            ), code(
                "SELECT ctid, xmin, xmax, id\n"
                "FROM ecommerce.orders\n"
                "ORDER BY id LIMIT 5;"
            )),
            ("Vacuum и wraparound", (
                "<p><code>VACUUM</code> помечает место переиспользуемым, <code>VACUUM FULL</code> "
                "переписывает таблицу и блокирует её. Autovacuum запускается по порогам мёртвых строк. "
                "XID ограничен 32 битами; при приближении к wraparound PostgreSQL уходит в защитный "
                "режим. Мониторьте <code>age(datfrozenxid)</code>.</p>"
            )),
            ("WAL и checkpoints", (
                "<p>WAL пишется до изменения страниц. Checkpoint фиксирует точку, с которой recovery "
                "может начаться. <code>fsync=off</code> допустим только на одноразовом стенде: "
                "он ломает durability.</p>"
            )),
            ("Память и стоимость", (
                "<p><code>shared_buffers</code> — кэш страниц, <code>work_mem</code> — на операцию "
                "сортировки/хэша (не на запрос целиком), <code>maintenance_work_mem</code> — для "
                "vacuum и индексов, <code>effective_cache_size</code> — подсказка планировщику, "
                "а не выделенная память.</p>"
            )),
            ("Системные представления", code(
                "SELECT pid, state, wait_event_type, wait_event, now() - query_start AS runtime, query\n"
                "FROM pg_stat_activity\n"
                "WHERE state <> 'idle'\n"
                "ORDER BY runtime DESC NULLS LAST;"
            )),
        ],
        ("<code>pg_stat_user_tables</code> — n_dead_tup, last_autovacuum; <code>pg_locks</code> — "
         "блокировки; <code>pg_stat_statements</code> — запросы; <code>pg_stat_database</code> — "
         "cache hit ratio. <code>pgstattuple</code> даёт точный bloat, но требует расширения."),
        ["VACUUM FULL в рабочее время.",
         "Долгая транзакция, удерживающая старый снимок.",
         "Тюнинг памяти без наблюдений.",
         "Игнорирование wraparound."],
        ["Читаю xmin/xmax и объясняю видимость.",
         "Проверяю bloat и autovacuum.",
         "Смотрю ожидания в pg_stat_activity."],
        "Модуль 14: продвинутый SQL.",
    ),
    _page(
        MODULES[13],
        ["Строить графовые запросы и KNN.", "Использовать grouping sets и ordered-set агрегаты.",
         "Писать собственные агрегаты."],
        ["Модули 6–7, 10–13."],
        [
            ("Графы и замыкания", (
                "<p>Рекурсивный CTE обходит граф; для повторяющихся запросов можно хранить транзитивное "
                "замыкание. Цена — стоимость поддержки при изменении рёбер. Для «кратчайшего пути» "
                "в PostgreSQL нет встроенного алгоритма: нужен recursive CTE с накоплением стоимости "
                "или расширение.</p>"
            )),
            ("KNN через LATERAL", (
                "<p>KNN (k-nearest neighbors) ищет k ближайших объектов по метрике расстояния. "
                "Для скалярного расстояния в PostgreSQL можно обойтись <code>ORDER BY ... LIMIT</code>, "
                "но без подходящего индекса это полный перебор и сортировка всех строк.</p>"
                + code(
                "SELECT c.id, p.id AS product_id, p.unit_price\n"
                "FROM ecommerce.customers c\n"
                "CROSS JOIN LATERAL (\n"
                "    SELECT id, unit_price\n"
                "    FROM ecommerce.products p\n"
                "    ORDER BY abs(p.unit_price - (1000 + c.id * 10))\n"
                "    LIMIT 3\n"
                ") p;"
                )
            )),
            ("GROUPING SETS", code(
                "SELECT status, date_trunc('month', created_at) AS month, count(*)\n"
                "FROM ecommerce.orders\n"
                "GROUP BY GROUPING SETS ((status), (month), ())\n"
                "ORDER BY status NULLS LAST, month NULLS LAST;"
            )),
            ("Ordered-set и свои агрегаты", (
                "<p><code>percentile_cont(0.5) WITHIN GROUP (ORDER BY total_amount)</code> считает "
                "медиану. Свой агрегат создаётся через <code>CREATE AGGREGATE</code> с функциями "
                "transition и final. Для параллельного выполнения нужна <code>combinefunc</code>.</p>"
            )),
            ("Границы JSONB", (
                "<p>JSONB не гарантирует типы и связи. Если поле участвует в JOIN, фильтрах и "
                "инвариантах — выносите его в столбец. JSONB оставляйте для действительно "
                "разреженных атрибутов.</p>"
            )),
        ],
        ("<code>GROUPING()</code> отличает NULL в данных от NULL, добавленного grouping sets. "
         "<code>FILTER</code> и <code>WITHIN GROUP</code> — разные механизмы. "
         "Свой агрегат должен корректно работать с NULL и пустым входом."),
        ["N+1 запросов вместо LATERAL/окна.",
         "Суммирование grouping sets без GROUPING().",
         "Свой агрегат без combinefunc и parallel safety.",
         "JSONB вместо реляционной модели."],
        ["Пишу графовый обход с защитой от цикла.",
         "Проверяю KNN на индексе.",
         "Различаю NULL данных и NULL агрегации."],
        "Модуль 15: высокая нагрузка.",
    ),
    _page(
        MODULES[14],
        ["Проектировать партиции и физическую модель.", "Оценивать конкурентность записи.",
         "Применять event sourcing и CDC осознанно."],
        ["Модули 9, 11–14."],
        [
            ("Партиционирование", (
                "<p>Range по времени — самый частый случай. Партиции уменьшают объём индексов и "
                "включают pruning, но каждая партиция — отдельная таблица: слишком много партиций "
                "увеличивает планирование и каталог. Ключ партиции должен присутствовать в частых "
                "фильтрах.</p>"
            ), code(
                "CREATE TABLE logistics.shipment_events_2025_01\n"
                "PARTITION OF logistics.shipment_events\n"
                "FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');"
            )),
            ("Event sourcing и CDC", (
                "<p>Append-only журнал хранит факты, а состояние — проекция. Плюс: аудит и replay. "
                "Минус: сложность чтения и версионирование событий. CDC читает WAL через logical "
                "decoding и доставляет изменения; нужен слот репликации и контроль за его отставанием.</p>"
            )),
            ("UUID и bigint", (
                "<p>UUID v4 случаен и фрагментирует B-tree; UUID v7/ULID сортируемы по времени. "
                "<code>bigint identity</code> компактнее и быстрее, но раскрывает количество и "
                "усложняет слияние источников. Выбор — компромисс.</p>"
            )),
            ("Конкуренция за запись", (
                "<p>Узкое место часто не CPU, а блокировки строк, WAL и fsync. Измеряйте "
                "<code>pg_stat_activity</code>, <code>pg_stat_database</code>, wait events и "
                "латентность коммита. Нагрузочный тест без профиля реальных запросов бесполезен.</p>"
            )),
        ],
        ("Declarative partitioning с PG 10+, <code>DETACH PARTITION CONCURRENTLY</code> с PG 14. "
         "Logical decoding требует <code>wal_level=logical</code>. Сжатие TOAST включается по типу "
         "и размеру, а не по желанию."),
        ["Слишком много мелких партиций.",
         "Случайный UUID как кластерный ключ.",
         "Шардирование без маршрутизации запросов.",
         "CDC без мониторинга слота."],
        ["Обосновываю ключ партиции запросами.",
         "Сравниваю UUID и bigint по цене записи.",
         "Проверяю pruning в EXPLAIN."],
        "Модуль 16: репликация и восстановление.",
    ),
    _page(
        MODULES[15],
        ["Выбирать тип репликации.", "Проверять backup/restore и PITR.",
         "Планировать миграции и capacity."],
        ["Модули 12–15."],
        [
            ("Репликация", (
                "<p>Physical streaming replication копирует WAL на уровне кластера; logical — "
                "изменения таблиц, можно реплицировать выборочно и между версиями. Read replica "
                "отстаёт: <code>pg_stat_replication</code> показывает <code>replay_lag</code>. "
                "Чтение с реплики требует модели consistency.</p>"
            )),
            ("Failover", (
                "<p>Failover без fencing опасен split-brain. Нужны кворум, witness, VIP/прокси и "
                "проверка, что старый primary остановлен. <code>pg_rewind</code> возвращает "
                "разошедшийся узел в кластер.</p>"
            )),
            ("Backup, restore, PITR", (
                "<p><code>pg_basebackup</code> — базовая копия; WAL-архив позволяет восстановить "
                "на момент времени. Проверка backup — это фактическое восстановление, а не наличие "
                "файла. RPO задаёт допустимую потерю данных, RTO — допустимое время простоя.</p>"
            ), code(
                "pg_basebackup -h primary -D /backup/base -Ft -z -P\n"
                "# restore: распаковать, настроить restore_command и recovery_target_time\n"
                "pg_ctl -D /var/lib/postgresql/data start"
            )),
            ("Online-миграции", (
                "<p>Добавление NOT NULL, переиндексация и изменение типа могут блокировать таблицу. "
                "Безопасный путь: новая колонка → backfill батчами → constraint NOT VALID → "
                "VALIDATE CONSTRAINT → переключение чтения. Для индексов — <code>CONCURRENTLY</code>.</p>"
            )),
            ("Capacity planning", (
                "<p>Считайте рост данных, WAL, индексов и пиковую конкурентность. Отдельно — "
                "стоимость vacuum и backup. Метрики: p95/p99 латентности, TPS, cache hit, "
                "размер таблиц, lag реплик, ошибки.</p>"
            )),
        ],
        ("<code>pg_stat_replication</code>, <code>pg_replication_slots</code>, "
         "<code>pg_stat_wal_receiver</code>. <code>pg_dump</code> — логическая копия, не замена PITR. "
         "<code>ALTER TABLE ... ADD COLUMN ... DEFAULT</code> в PG 11+ не переписывает таблицу для "
         "константного default."),
        ["Backup без restore-теста.",
         "Failover без fencing.",
         "Миграция с ACCESS EXCLUSIVE на часы.",
         "RPO/RTO не заданы."],
        ["Описываю RPO/RTO и проверяю восстановление.",
         "Смотрю lag и слоты репликации.",
         "Планирую миграцию по шагам с откатом."],
        "Финал: проекты и design review.",
    ),
]

THEORY_BY_SLUG = {page["slug"]: page for page in THEORY_PAGES}


def glossary_page() -> dict[str, Any]:
    return {
        "slug": "glossary",
        "module": 0,
        "level": "all",
        "title": "Словарь терминов",
        "kicker": "Справочник",
        "summary": "Короткие определения терминов, которые встречаются в модулях и задачах.",
        "read": "4 мин",
        "topics": [],
        "goals": [],
        "prerequisites": [],
        "sections": [("Термины", "<dl>" + "".join(
            f"<dt><strong>{escape(term)}</strong></dt><dd>{escape(description)}</dd>"
            for term, description in GLOSSARY
        ) + "</dl>")],
        "postgres": "",
        "mistakes": [],
        "checklist": [],
        "next_step": "Вернитесь к модулю, где встретился термин.",
    }


def antipatterns_page() -> dict[str, Any]:
    rows = "".join(
        f"<tr><td><strong>{escape(name)}</strong></td><td>{escape(problem)}</td>"
        f"<td>{escape(fix)}</td></tr>"
        for name, problem, fix in ANTIPATTERNS
    )
    return {
        "slug": "antipatterns",
        "module": 0,
        "level": "all",
        "title": "Антипаттерны",
        "kicker": "Справочник",
        "summary": "Ошибки, которые чаще всего повторяются в задачах и на ревью.",
        "read": "5 мин",
        "topics": [],
        "goals": [],
        "prerequisites": [],
        "sections": [(
            "Ошибка → последствие → исправление",
            "<div class='table-wrap'><table><thead><tr><th>Антипаттерн</th><th>Что ломается</th>"
            "<th>Как исправить</th></tr></thead><tbody>" + rows + "</tbody></table></div>",
        )],
        "postgres": "",
        "mistakes": [],
        "checklist": [],
        "next_step": "Найдите антипаттерн в своём решении и объясните, чем он опасен.",
    }
