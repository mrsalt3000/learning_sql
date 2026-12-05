"""Задачи Middle: модули 5–8."""

from __future__ import annotations

from .tasks_common import manual_task, sql_task

TASKS = [
    # Модуль 5
    sql_task(
        "hr_middle_05_001", 5, "query",
        "Сотрудники с зарплатой выше руководителя",
        "Self-join по оргструктуре и истории ставок.",
        "<p>Self-join соединяет таблицу с собой под разными псевдонимами. Здесь сотрудник "
        "сравнивается с менеджером через <code>manager_id</code>. Текущая ставка — строка "
        "с <code>valid_to IS NULL</code>.</p>",
        "<p>Верните <code>employee_id</code>, <code>employee_name</code>, <code>salary</code>, "
        "<code>manager_name</code>, <code>manager_salary</code> сотрудников, чья текущая ставка "
        "выше текущей ставки руководителя. Сортируйте по <code>employee_id</code>.</p>",
        ["hr.employees", "hr.salary_history"],
        ["Два JOIN к salary_history: для сотрудника и для менеджера.",
         "Фильтр <code>valid_to IS NULL</code>.", "Сравнение sh.amount > msh.amount."],
        """SELECT e.id AS employee_id,
       e.full_name AS employee_name,
       sh.amount AS salary,
       m.full_name AS manager_name,
       msh.amount AS manager_salary
FROM hr.employees e
JOIN hr.salary_history sh
  ON sh.employee_id = e.id AND sh.valid_to IS NULL
JOIN hr.employees m ON m.id = e.manager_id
JOIN hr.salary_history msh
  ON msh.employee_id = m.id AND msh.valid_to IS NULL
WHERE sh.amount > msh.amount
ORDER BY e.id""",
        "<p>Дважды используемая таблица требует разных псевдонимов. Условие "
        "<code>valid_to IS NULL</code> отсекает исторические ставки; без него сотрудник "
        "сравнивался бы со всеми прошлыми версиями.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_05_002", 5, "query",
        "Клиенты без доставленных заказов",
        "Anti-join через NOT EXISTS.",
        "<p><code>NOT EXISTS</code> — это anti-join: он проверяет отсутствие строки и не "
        "размножает результат. В отличие от <code>NOT IN</code>, NULL в подзапросе не ломает логику.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code> клиентов, у которых нет ни одного "
        "заказа в статусе <code>delivered</code>. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["Коррелированный подзапрос по customer_id.", "Условие status = 'delivered'.",
         "NOT EXISTS."],
        """SELECT c.id, c.full_name
FROM ecommerce.customers c
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.orders o
    WHERE o.customer_id = c.id AND o.status = 'delivered'
)
ORDER BY c.id""",
        "<p>Клиенты без заказов тоже попадут в результат: у них тем более нет доставленных. "
        "Это соответствует формулировке.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_05_003", 5, "query",
        "Товары в одной категории, но не в другой",
        "Операция EXCEPT.",
        "<p><code>EXCEPT</code> возвращает строки первого множества, которых нет во втором. "
        "Он убирает дубликаты; <code>EXCEPT ALL</code> сохраняет кратность.</p>",
        "<p>Верните <code>product_id</code>, <code>name</code> товаров, которые входят в "
        "категорию 2, но не входят в категорию 8. Сортируйте по <code>product_id</code>.</p>",
        ["ecommerce.product_categories", "ecommerce.products"],
        ["Сначала множество product_id категории 2.",
         "Вычтите множество категории 8 через EXCEPT.", "Соедините с products для имени."],
        """SELECT p.id AS product_id, p.name
FROM ecommerce.products p
WHERE p.id IN (
    SELECT product_id FROM ecommerce.product_categories WHERE category_id = 2
    EXCEPT
    SELECT product_id FROM ecommerce.product_categories WHERE category_id = 8
)
ORDER BY p.id""",
        "<p><code>EXCEPT</code> требует совместимых типов и количества столбцов. "
        "Если нужны дубликаты, используйте <code>EXCEPT ALL</code>.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_05_004", 5, "query",
        "Три последних заказа каждого клиента",
        "LATERAL top-N по группам.",
        "<p><code>LATERAL</code> позволяет подзапросу ссылаться на текущую строку внешнего "
        "запроса. Это естественный способ сделать top-N по каждой группе без оконной функции.</p>",
        "<p>Верните <code>customer_id</code>, <code>order_id</code>, <code>total_amount</code>, "
        "<code>created_at</code> трёх последних заказов каждого клиента. Сортируйте по "
        "<code>customer_id</code>, затем по <code>created_at DESC, order_id DESC</code>.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["CROSS JOIN LATERAL (SELECT ... WHERE customer_id = c.id ... LIMIT 3).",
         "Внутри LATERAL — ORDER BY created_at DESC, id DESC.",
         "Внешняя сортировка по customer_id."],
        """SELECT c.id AS customer_id,
       o.id AS order_id,
       o.total_amount,
       o.created_at
FROM ecommerce.customers c
CROSS JOIN LATERAL (
    SELECT id, total_amount, created_at
    FROM ecommerce.orders o
    WHERE o.customer_id = c.id
    ORDER BY created_at DESC, id DESC
    LIMIT 3
) o
ORDER BY c.id, o.created_at DESC, o.id DESC""",
        "<p><code>CROSS JOIN LATERAL</code> не отбрасывает клиентов без заказов, но "
        "подзапрос вернёт для них ноль строк, поэтому в результате их не будет. "
        "Для сохранения клиентов нужен <code>LEFT JOIN LATERAL ... ON true</code>.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "hr_middle_05_005", 5, "query",
        "Пары коллег в одном отделе",
        "Self-join с условием e1.id < e2.id.",
        "<p>Self-join без условия <code>e1.id &lt; e2.id</code> даст каждую пару дважды "
        "и добавит пары сотрудника с самим собой. Условие делает пару неупорядоченной и уникальной.</p>",
        "<p>Верните <code>department_id</code>, <code>employee_a</code>, <code>employee_b</code>, "
        "<code>name_a</code>, <code>name_b</code> для пар сотрудников одного отдела. "
        "Сортируйте по <code>department_id</code>, <code>employee_a</code>, <code>employee_b</code>.</p>",
        ["hr.employees"],
        ["Два псевдонима employees.", "e1.department_id = e2.department_id.",
         "e1.id < e2.id."],
        """SELECT e1.department_id,
       e1.id AS employee_a,
       e2.id AS employee_b,
       e1.full_name AS name_a,
       e2.full_name AS name_b
FROM hr.employees e1
JOIN hr.employees e2
  ON e1.department_id = e2.department_id
 AND e1.id < e2.id
ORDER BY e1.department_id, e1.id, e2.id""",
        "<p>Порядок <code>&lt;</code> — это не про бизнес-иерархию, а про то, чтобы каждая "
        "неупорядоченная пара встретилась один раз.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_05_006", 5, "query",
        "Клиенты и с оплатой, и с возвратом",
        "Пересечение множеств INTERSECT.",
        "<p><code>INTERSECT</code> возвращает общие строки двух множеств. "
        "Он убирает дубликаты, поэтому повторные заказы клиента не влияют на результат.</p>",
        "<p>Верните <code>customer_id</code> клиентов, у которых есть и заказ в статусе "
        "<code>paid</code>, и заказ в статусе <code>refunded</code>. Сортируйте по <code>customer_id</code>.</p>",
        ["ecommerce.orders"],
        ["Два SELECT customer_id с разными статусами.", "Соедините через INTERSECT.",
         "ORDER BY customer_id."],
        """SELECT customer_id FROM ecommerce.orders WHERE status = 'paid'
INTERSECT
SELECT customer_id FROM ecommerce.orders WHERE status = 'refunded'
ORDER BY customer_id""",
        "<p><code>INTERSECT</code> сравнивает целые строки. Если добавить столбец статуса, "
        "пересечение почти наверняка станет пустым.</p>",
        order=True,
    ),
    manual_task(
        "hr_middle_05_007", 5, "design",
        "Adjacency list или closure table",
        "Выбрать модель хранения оргструктуры.",
        "<p>Adjacency list хранит <code>parent_id</code> и дёшев в записи, но каждый обход "
        "требует рекурсии. Closure table хранит все пути и ускоряет чтение, но дороже в записи "
        "и требует поддержки при перемещении узлов.</p>",
        "<p>Сравните две модели для <code>hr.departments</code> и <code>hr.employees</code>: "
        "запросы «все подчинённые», «путь до корня», «переместить отдел». Предложите выбор "
        "и миграцию.</p>",
        ["hr.departments", "hr.employees"],
        ["Оцените частоту чтения и записи.",
         "Closure table: таблица (ancestor_id, descendant_id, depth).",
         "Перемещение узла требует пересчёта путей."],
        """-- Closure table
CREATE TABLE hr.department_paths (
    ancestor_id   integer NOT NULL REFERENCES hr.departments(id),
    descendant_id integer NOT NULL REFERENCES hr.departments(id),
    depth         integer NOT NULL CHECK (depth >= 0),
    PRIMARY KEY (ancestor_id, descendant_id)
);

-- Все потомки отдела 2
SELECT d.*
FROM hr.department_paths p
JOIN hr.departments d ON d.id = p.descendant_id
WHERE p.ancestor_id = 2 AND p.depth > 0;""",
        "<p><b>Adjacency list</b> проще и достаточен, если обходы редки. <b>Closure table</b> "
        "оправдана при частых обходах и редких перемещениях. <b>Миграция:</b> заполнить пути "
        "рекурсией, затем поддерживать триггером или процедурой перемещения.</p>",
        rubric=[
            "Сравнены стоимость чтения и записи.",
            "Показан запрос «все потомки» для выбранной модели.",
            "Описано сопровождение при перемещении узла.",
        ],
        difficulty=3,
    ),
    manual_task(
        "hr_middle_05_008", 5, "performance",
        "NOT IN по nullable manager_id",
        "Почему анти-join может вернуть пусто.",
        "<p>В <code>hr.employees.manager_id</code> есть NULL (у CEO и внешнего советника). "
        "Подзапрос <code>SELECT manager_id FROM employees</code> вернёт NULL, и "
        "<code>NOT IN</code> перестанет быть истинным для всех строк.</p>",
        "<p>Запрос «сотрудники, которые не являются руководителями»:</p>"
        "<pre><code>SELECT id FROM hr.employees\n"
        "WHERE id NOT IN (SELECT manager_id FROM hr.employees);</code></pre>"
        "<p>Объясните результат и перепишите запрос.</p>",
        ["hr.employees"],
        ["Проверьте, есть ли NULL в manager_id.",
         "NOT EXISTS не зависит от NULL.",
         "Сравните количество строк."],
        """SELECT e.id
FROM hr.employees e
WHERE NOT EXISTS (
    SELECT 1 FROM hr.employees m WHERE m.manager_id = e.id
)
ORDER BY e.id;""",
        "<p><b>Результат исходного запроса:</b> пусто, потому что среди manager_id есть NULL. "
        "<b>Исправление:</b> <code>NOT EXISTS</code> или <code>NOT IN (... WHERE manager_id IS NOT NULL)</code>. "
        "<b>Проверка:</b> количество не-руководителей должно быть равно всем минус уникальные manager_id.</p>",
        rubric=[
            "Найден NULL в manager_id.",
            "Объяснено поведение NOT IN.",
            "Предложен NOT EXISTS и проверка количества.",
        ],
        difficulty=2,
    ),

    # Модуль 6
    sql_task(
        "hr_middle_06_001", 6, "query",
        "Все подразделения Engineering",
        "Рекурсивный обход вниз от отдела 2.",
        "<p>Рекурсивный CTE состоит из якоря и рекурсивной части. Якорь задаёт стартовый узел, "
        "рекурсивная часть присоединяет дочерние строки к предыдущей итерации.</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>depth</code>, <code>path</code> "
        "для отдела 2 и всех его потомков. Сортируйте по <code>path</code>.</p>",
        ["hr.departments"],
        ["Якорь: <code>WHERE id = 2</code>.", "Рекурсия: <code>JOIN ... ON parent_id = d.id</code>.",
         "Путь — <code>ARRAY[id]</code>, затем <code>path || id</code>."],
        """WITH RECURSIVE d AS (
    SELECT id, name, parent_id, 1 AS depth, ARRAY[id] AS path
    FROM hr.departments
    WHERE id = 2
    UNION ALL
    SELECT c.id, c.name, c.parent_id, d.depth + 1, d.path || c.id
    FROM hr.departments c
    JOIN d ON c.parent_id = d.id
)
SELECT id, name, depth, path
FROM d
ORDER BY path""",
        "<p><code>depth</code> удобен для отступа, <code>path</code> — для стабильной сортировки "
        "и защиты от циклов. В корректной оргструктуре циклов нет, но защита всё равно полезна.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "hr_middle_06_002", 6, "query",
        "Иерархия сотрудников от CEO",
        "Рекурсивный обход по manager_id.",
        "<p>Иерархия сотрудников — это дерево, где <code>manager_id</code> ссылается на "
        "<code>employees.id</code>. Рекурсия идёт от корня вниз.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code>, <code>manager_id</code>, "
        "<code>depth</code>, <code>path</code> для CEO (id = 1) и всех подчинённых. "
        "Сортируйте по <code>path</code>.</p>",
        ["hr.employees"],
        ["Якорь: id = 1.", "Рекурсия: e.manager_id = h.id.", "Путь из id."],
        """WITH RECURSIVE h AS (
    SELECT id, full_name, manager_id, 1 AS depth, ARRAY[id] AS path
    FROM hr.employees
    WHERE id = 1
    UNION ALL
    SELECT e.id, e.full_name, e.manager_id, h.depth + 1, h.path || e.id
    FROM hr.employees e
    JOIN h ON e.manager_id = h.id
)
SELECT id, full_name, manager_id, depth, path
FROM h
ORDER BY path""",
        "<p>Сотрудник 40 с <code>manager_id IS NULL</code> не попадёт в результат: он не "
        "подчинён CEO. Если нужен лес, начните со всех строк <code>manager_id IS NULL</code>.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_06_003", 6, "query",
        "Путь категории по названиям",
        "Рекурсия с массивом текстовых имён.",
        "<p>Путь можно хранить не только как массив id, но и как массив названий. "
        "Это удобно для отображения, но менее устойчиво к переименованию.</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>path</code> (массив названий от корня) "
        "для всех категорий. Сортируйте по <code>path</code>.</p>",
        ["ecommerce.categories"],
        ["Якорь — <code>parent_id IS NULL</code>.",
         "Путь: <code>ARRAY[name]::text[]</code>, затем <code>path || name</code>.",
         "Сортировка по path."],
        """WITH RECURSIVE c AS (
    SELECT id, name, parent_id, ARRAY[name]::text[] AS path
    FROM ecommerce.categories
    WHERE parent_id IS NULL
    UNION ALL
    SELECT ch.id, ch.name, ch.parent_id, c.path || ch.name
    FROM ecommerce.categories ch
    JOIN c ON ch.parent_id = c.id
)
SELECT id, name, path
FROM c
ORDER BY path""",
        "<p>Тип массива нужно привести явно: <code>ARRAY[name]</code> может вывестись как "
        "<code>text[]</code> и без приведения, но явность защищает от сюрпризов.</p>",
        order=True,
    ),
    sql_task(
        "logistics_middle_06_004", 6, "query",
        "Максимальное опоздание по маршрутам",
        "Агрегация отклонения actual_at от planned_at.",
        "<p>Опоздание — это разница <code>actual_at - planned_at</code>. "
        "<code>extract(epoch ...)</code> переводит интервал в секунды, деление на 60 — в минуты.</p>",
        "<p>Верните <code>route_id</code>, <code>max_delay_minutes</code>, <code>late_points</code> "
        "для маршрутов, где есть точки с <code>actual_at &gt; planned_at</code>. "
        "Сортируйте по <code>route_id</code>.</p>",
        ["logistics.route_points"],
        ["Фильтр actual_at IS NOT NULL AND actual_at > planned_at.",
         "extract(epoch from actual_at - planned_at) / 60.",
         "MAX и COUNT."],
        """SELECT route_id,
       max(round(extract(epoch FROM (actual_at - planned_at)) / 60))::int
           AS max_delay_minutes,
       count(*) AS late_points
FROM logistics.route_points
WHERE actual_at IS NOT NULL
  AND actual_at > planned_at
GROUP BY route_id
ORDER BY route_id""",
        "<p><code>max(round(...))</code> применяет округление к каждой строке, затем берёт "
        "максимум. Если округлить после максимума, результат может отличаться на минуту.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_06_005", 6, "query",
        "Помесячная выручка через CTE",
        "Именованный шаг и агрегация.",
        "<p>CTE делает запрос читаемым: сначала фильтр и агрегация по месяцам, затем "
        "сортировка. В PostgreSQL 12+ CTE может быть встроен, поэтому план нужно проверять, "
        "а не предполагать.</p>",
        "<p>Верните <code>month</code> и <code>revenue</code> за 2025 год, используя CTE. "
        "Сортируйте по <code>month</code>.</p>",
        ["ecommerce.orders"],
        ["WITH monthly AS (SELECT date_trunc(...), sum(...) ...)",
         "Фильтр по 2025 году внутри CTE.", "ROUND до копеек."],
        """WITH monthly AS (
    SELECT date_trunc('month', created_at) AS month,
           sum(total_amount) AS revenue
    FROM ecommerce.orders
    WHERE created_at >= '2025-01-01'
      AND created_at <  '2026-01-01'
    GROUP BY date_trunc('month', created_at)
)
SELECT month, round(revenue, 2) AS revenue
FROM monthly
ORDER BY month""",
        "<p>CTE не гарантирует материализацию. Если он используется дважды, PostgreSQL может "
        "посчитать его дважды или материализовать — это зависит от версии и стоимости.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_06_006", 6, "query",
        "Дни января без заказов",
        "generate_series и NOT EXISTS.",
        "<p><code>generate_series</code> создаёт полный календарь. Анти-join находит дни, "
        "для которых нет заказов. Это надёжнее, чем искать пропуски в уже агрегированных данных.</p>",
        "<p>Верните <code>day</code> за январь 2025, в которые не было ни одного заказа. "
        "Сортируйте по <code>day</code>.</p>",
        ["ecommerce.orders"],
        ["Сгенерируйте дни с 1 по 31 января.",
         "NOT EXISTS с полуоткрытым интервалом дня.",
         "Приведите к date."],
        """SELECT d::date AS day
FROM generate_series('2025-01-01'::date, '2025-01-31'::date, interval '1 day') AS d
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.orders o
    WHERE o.created_at >= d
      AND o.created_at <  d + interval '1 day'
)
ORDER BY day""",
        "<p>Интервал дня — <code>[d, d + 1 day)</code>. Сравнение <code>created_at::date = d</code> "
        "тоже сработает, но приведение может помешать индексу по <code>created_at</code>.</p>",
        order=True,
        difficulty=2,
    ),
    manual_task(
        "hr_middle_06_007", 6, "design",
        "Модель дерева для оргструктуры",
        "Adjacency list, path enumeration или nested sets.",
        "<p>Три классические модели дерева: <code>parent_id</code>, материализованный путь "
        "и вложенные множества. У каждой своя цена чтения, записи и перемещения узлов.</p>",
        "<p>Выберите модель для <code>hr.departments</code> с частыми запросами «все подчинённые» "
        "и редкими перемещениями. Обоснуйте и покажите DDL.</p>",
        ["hr.departments"],
        ["Path enumeration хранит строку '1/2/3'.",
         "Nested sets быстры на чтение, но дороги на запись.",
         "Recursive CTE работает с любой моделью."],
        """-- Рекомендация: adjacency list + recursive CTE
-- Для частых обходов добавить closure table (см. задачу hr_middle_05_007).
CREATE INDEX ix_departments_parent_id ON hr.departments (parent_id);""",
        "<p>Для оргструктуры с редкими перемещениями достаточно <code>parent_id</code> и "
        "рекурсивного CTE. Closure table добавляют при частых обходах. Nested sets здесь "
        "проигрывают из-за дорогих перемещений.</p>",
        rubric=[
            "Сравнены минимум две модели.",
            "Выбор привязан к частоте чтения/записи.",
            "Показан DDL и индекс.",
        ],
        difficulty=3,
    ),
    manual_task(
        "hr_middle_06_008", 6, "performance",
        "Рекурсия без защиты от цикла",
        "Что произойдёт при цикле в manager_id.",
        "<p>Рекурсивный CTE с <code>UNION ALL</code> будет бесконечно порождать строки, "
        "если в данных есть цикл. Ограничение глубины спасает от зависания, но не объясняет данные.</p>",
        "<p>Предложите защиту от цикла для обхода <code>hr.employees</code> и способ "
        "обнаружить цикл в данных.</p>",
        ["hr.employees"],
        ["Массив посещённых id и <code>NOT id = ANY(path)</code>.",
         "Синтаксис <code>CYCLE id SET is_cycle USING path</code> (PG 14+).",
         "Проверка: рекурсия не должна возвращать повторяющийся id."],
        """WITH RECURSIVE h AS (
    SELECT id, manager_id, ARRAY[id] AS path
    FROM hr.employees WHERE id = 1
    UNION ALL
    SELECT e.id, e.manager_id, h.path || e.id
    FROM hr.employees e
    JOIN h ON e.manager_id = h.id
    WHERE NOT e.id = ANY(h.path)
)
SELECT * FROM h;""",
        "<p><b>Защита:</b> путь и проверка <code>NOT ... = ANY(path)</code>. <b>Обнаружение:</b> "
        "запрос на циклы через рекурсию с <code>CYCLE</code> или проверка, что любой путь "
        "не содержит повторяющегося id. <b>Глубина</b> — предохранитель, а не лечение.</p>",
        rubric=[
            "Предложена защита от цикла, а не только LIMIT глубины.",
            "Показан способ обнаружить цикл.",
            "Учтена версия PostgreSQL (CYCLE с 14).",
        ],
        difficulty=2,
    ),

    # Модуль 7
    sql_task(
        "ecommerce_middle_07_001", 7, "query",
        "Топ-3 товара в каждой категории",
        "ROW_NUMBER с PARTITION BY.",
        "<p>Оконная функция считает по разделу, не схлопывая строки. "
        "<code>row_number() OVER (PARTITION BY category ORDER BY revenue DESC)</code> "
        "нумерует товары внутри категории.</p>",
        "<p>Верните <code>category_id</code>, <code>product_id</code>, <code>revenue</code>, "
        "<code>rn</code> для трёх товаров с наибольшей выручкой в каждой основной категории "
        "(<code>is_primary</code>). Сортируйте по <code>category_id</code>, <code>rn</code>.</p>",
        ["ecommerce.order_items", "ecommerce.product_categories"],
        ["Сначала выручка по product_id.",
         "Присоедините primary-категории.", "row_number() OVER (PARTITION BY category_id ...)."],
        """WITH product_revenue AS (
    SELECT product_id, sum(quantity * unit_price) AS revenue
    FROM ecommerce.order_items
    GROUP BY product_id
), ranked AS (
    SELECT pc.category_id,
           pr.product_id,
           pr.revenue,
           row_number() OVER (
               PARTITION BY pc.category_id
               ORDER BY pr.revenue DESC, pr.product_id
           ) AS rn
    FROM product_revenue pr
    JOIN ecommerce.product_categories pc
      ON pc.product_id = pr.product_id AND pc.is_primary
)
SELECT category_id, product_id, round(revenue, 2) AS revenue, rn
FROM ranked
WHERE rn <= 3
ORDER BY category_id, rn""",
        "<p>Фильтр по <code>rn</code> нельзя ставить в тот же <code>SELECT</code>, где считается "
        "окно: нужен внешний запрос или CTE. Это типичная ошибка новичков.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_07_002", 7, "query",
        "Накопительная выручка по дням",
        "SUM OVER с ORDER BY.",
        "<p>Агрегат с <code>OVER (ORDER BY day)</code> считает накопительную сумму. "
        "Без <code>ORDER BY</code> он посчитал бы сумму по всему разделу для каждой строки.</p>",
        "<p>Верните <code>day</code>, <code>revenue</code>, <code>running_total</code> за 2025 год. "
        "Сортируйте по <code>day</code>.</p>",
        ["ecommerce.orders"],
        ["Сначала дневная выручка в CTE.",
         "Затем SUM(revenue) OVER (ORDER BY day).", "ROUND до копеек."],
        """WITH daily AS (
    SELECT created_at::date AS day, sum(total_amount) AS revenue
    FROM ecommerce.orders
    WHERE created_at >= '2025-01-01'
      AND created_at <  '2026-01-01'
    GROUP BY created_at::date
)
SELECT day,
       round(revenue, 2) AS revenue,
       round(sum(revenue) OVER (ORDER BY day), 2) AS running_total
FROM daily
ORDER BY day""",
        "<p>Окно выполняется после агрегации: сначала строки схлопываются по дням, затем "
        "считается накопительная сумма по уже агрегированным значениям.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_07_003", 7, "query",
        "Месячный рост MoM",
        "LAG и NULLIF.",
        "<p><code>LAG(revenue) OVER (ORDER BY month)</code> возвращает значение предыдущей "
        "строки. <code>NULLIF(prev, 0)</code> защищает от деления на ноль.</p>",
        "<p>Верните <code>month</code>, <code>revenue</code>, <code>prev_revenue</code>, "
        "<code>mom_pct</code> за 2025 год. Для января <code>prev_revenue</code> и "
        "<code>mom_pct</code> равны NULL. Сортируйте по <code>month</code>.</p>",
        ["ecommerce.orders"],
        ["CTE с помесячной выручкой.", "LAG(revenue) OVER (ORDER BY month).",
         "100.0 * (revenue - prev) / NULLIF(prev, 0)."],
        """WITH monthly AS (
    SELECT date_trunc('month', created_at) AS month,
           sum(total_amount) AS revenue
    FROM ecommerce.orders
    WHERE created_at >= '2025-01-01'
      AND created_at <  '2026-01-01'
    GROUP BY date_trunc('month', created_at)
)
SELECT month,
       round(revenue, 2) AS revenue,
       round(lag(revenue) OVER (ORDER BY month), 2) AS prev_revenue,
       round(100.0 * (revenue - lag(revenue) OVER (ORDER BY month))
             / nullif(lag(revenue) OVER (ORDER BY month), 0), 1) AS mom_pct
FROM monthly
ORDER BY month""",
        "<p>MoM считается по полным месяцам. Если месяц неполный, сравнение с предыдущим "
        "вводит в заблуждение; это ограничение данных, а не SQL.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_07_004", 7, "query",
        "Первый и последний заказ клиента",
        "array_agg с ORDER BY.",
        "<p><code>array_agg(value ORDER BY ...)</code> собирает значения в массив в заданном "
        "порядке. Первый элемент — нужная граница. Это компактная альтернатива двум оконным "
        "функциям или двум LATERAL-подзапросам.</p>",
        "<p>Верните <code>customer_id</code>, <code>first_order_id</code>, <code>first_at</code>, "
        "<code>last_order_id</code>, <code>last_at</code> для каждого клиента с заказами. "
        "Сортируйте по <code>customer_id</code>.</p>",
        ["ecommerce.orders"],
        ["GROUP BY customer_id.", "array_agg(id ORDER BY created_at, id)[1].",
         "Для последнего — ORDER BY DESC."],
        """SELECT customer_id,
       (array_agg(id ORDER BY created_at, id))[1] AS first_order_id,
       (array_agg(created_at ORDER BY created_at, id))[1] AS first_at,
       (array_agg(id ORDER BY created_at DESC, id DESC))[1] AS last_order_id,
       (array_agg(created_at ORDER BY created_at DESC, id DESC))[1] AS last_at
FROM ecommerce.orders
GROUP BY customer_id
ORDER BY customer_id""",
        "<p>Массив в памяти может быть большим, если у клиента миллионы заказов. Для такого "
        "случая лучше <code>DISTINCT ON</code> или отдельные LATERAL-запросы с индексом.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_07_005", 7, "query",
        "Товары с чёрным цветом и гарантией 24 месяца",
        "Извлечение полей JSONB.",
        "<p><code>attributes-&gt;&gt;'key'</code> возвращает текст, <code>-&gt;</code> — JSON. "
        "Containment <code>@&gt;</code> проверяет вложенный объект. Для числа нужно приведение типа.</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>brand</code>, "
        "<code>warranty_months</code> товаров с цветом <code>black</code> и гарантией 24 месяца. "
        "Сортируйте по <code>id</code>.</p>",
        ["ecommerce.products"],
        ["attributes @> '{\"color\":\"black\"}'::jsonb.",
         "(attributes->>'warranty_months')::int = 24.",
         "brand — attributes->>'brand'."],
        """SELECT id, name,
       attributes->>'brand' AS brand,
       (attributes->>'warranty_months')::int AS warranty_months
FROM ecommerce.products
WHERE attributes @> '{"color": "black"}'::jsonb
  AND (attributes->>'warranty_months')::int = 24
ORDER BY id""",
        "<p>Containment по JSONB может использовать GIN-индекс. Приведение к int в фильтре "
        "уже не индексируется обычным GIN — это тема модуля 11.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_07_006", 7, "query",
        "Количество товаров по тегам",
        "unnest и array_agg.",
        "<p><code>unnest</code> разворачивает массив в строки. Обратная операция — "
        "<code>array_agg</code>. Это позволяет хранить теги в массиве и при этом агрегировать по ним.</p>",
        "<p>Верните <code>tag</code>, <code>product_count</code>, <code>products</code> "
        "(массив названий по алфавиту) для каждого тега. Сортируйте по <code>tag</code>.</p>",
        ["ecommerce.products"],
        ["CROSS JOIN LATERAL unnest(tags) AS t(tag).",
         "GROUP BY tag.", "array_agg(name ORDER BY name)."],
        """SELECT t.tag,
       count(*) AS product_count,
       array_agg(p.name ORDER BY p.name) AS products
FROM ecommerce.products p
CROSS JOIN LATERAL unnest(p.tags) AS t(tag)
GROUP BY t.tag
ORDER BY t.tag""",
        "<p>Если у товара нет тегов, <code>CROSS JOIN LATERAL</code> отбросит его. "
        "Для сохранения таких товаров нужен <code>LEFT JOIN LATERAL ... ON true</code> и "
        "обработка NULL.</p>",
        order=True,
        difficulty=2,
    ),
    manual_task(
        "ecommerce_middle_07_007", 7, "design",
        "Модель событий воронки",
        "Одна таблица событий или отдельные таблицы шагов.",
        "<p>Событийная модель хранит факты «что произошло» с временем и свойствами. "
        "Воронка строится по последовательности событий внутри сессии. Отдельные таблицы шагов "
        "дублируют данные и усложняют добавление новых событий.</p>",
        "<p>Предложите модель для <code>ecommerce.customer_events</code>: обязательные поля, "
        "индексы, как считать воронку и как обрабатывать поздние события.</p>",
        ["ecommerce.customer_events"],
        ["Поля: event_id, session_id, customer_id, event_type, occurred_at, properties.",
         "Индекс по (session_id, occurred_at).",
         "Поздние события не меняют порядок, но меняют агрегаты."],
        """CREATE TABLE ecommerce.customer_events (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer REFERENCES ecommerce.customers(id),
    session_id  uuid NOT NULL,
    event_type  text NOT NULL,
    occurred_at timestamptz NOT NULL,
    ingested_at timestamptz NOT NULL DEFAULT now(),
    properties  jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX ix_customer_events_session_time
    ON ecommerce.customer_events (session_id, occurred_at, id);""",
        "<p>Событийная модель должна различать <code>occurred_at</code> и <code>ingested_at</code>. "
        "Воронка считается по <code>occurred_at</code>, а пересчёт — по <code>ingested_at</code>. "
        "Индекс по сессии и времени поддерживает последовательный анализ.</p>",
        rubric=[
            "Разделены occurred_at и ingested_at.",
            "Есть индекс под анализ сессии.",
            "Описано, как считать последовательность шагов.",
        ],
        difficulty=3,
    ),
    manual_task(
        "ecommerce_middle_07_008", 7, "performance",
        "LAST_VALUE и фрейм",
        "Почему LAST_VALUE возвращает не то, что ожидали.",
        "<p>По умолчанию с <code>ORDER BY</code> фрейм заканчивается на текущей строке. "
        "<code>LAST_VALUE</code> вернёт текущую строку, а не последнюю в разделе. "
        "Нужен явный фрейм до конца раздела.</p>",
        "<p>Запрос должен показать последний статус заказа в каждой строке истории:</p>"
        "<pre><code>SELECT order_id, status,\n"
        "       last_value(status) OVER (PARTITION BY order_id ORDER BY changed_at) AS last_status\n"
        "FROM ecommerce.order_status_history;</code></pre>"
        "<p>Объясните результат и исправьте запрос.</p>",
        ["ecommerce.order_status_history"],
        ["Добавьте ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING.",
         "Или используйте FIRST_VALUE с ORDER BY DESC.",
         "Проверьте на заказе с несколькими статусами."],
        """SELECT order_id, status,
       last_value(status) OVER (
           PARTITION BY order_id
           ORDER BY changed_at, id
           ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
       ) AS last_status
FROM ecommerce.order_status_history
ORDER BY order_id, changed_at, id""",
        "<p><b>Причина:</b> фрейм по умолчанию <code>RANGE ... CURRENT ROW</code>. "
        "<b>Исправление:</b> явный фрейм до конца раздела. <b>Альтернатива:</b> "
        "<code>first_value(status) OVER (... ORDER BY changed_at DESC)</code>.</p>",
        rubric=[
            "Объяснён фрейм по умолчанию.",
            "Показан явный фрейм или альтернатива.",
            "Проверено на заказе с несколькими статусами.",
        ],
        difficulty=2,
    ),

    # Модуль 8
    sql_task(
        "ecommerce_middle_08_001", 8, "query",
        "Клиенты с несколькими адресами",
        "GROUP BY и HAVING.",
        "<p><code>HAVING</code> фильтрует группы после агрегации. Здесь нужно оставить "
        "клиентов, у которых больше одного адреса.</p>",
        "<p>Верните <code>customer_id</code>, <code>address_count</code> клиентов с более чем "
        "одним адресом. Сортируйте по количеству по убыванию, затем по <code>customer_id</code>.</p>",
        ["ecommerce.addresses"],
        ["GROUP BY customer_id.", "COUNT(*).", "HAVING count(*) > 1."],
        """SELECT customer_id, count(*) AS address_count
FROM ecommerce.addresses
GROUP BY customer_id
HAVING count(*) > 1
ORDER BY address_count DESC, customer_id""",
        "<p><code>WHERE</code> не может фильтровать агрегат: на момент WHERE групп ещё нет. "
        "Для этого существует <code>HAVING</code>.</p>",
        order=True,
    ),
    sql_task(
        "fintech_middle_08_002", 8, "query",
        "Заказы с расхождением оплат",
        "Сверить сумму заказа с успешными платежами.",
        "<p>Оплата — отдельный факт. У заказа может быть несколько попыток, но успешная "
        "сумма должна совпадать с суммой заказа. Расхождение — ошибка данных или бизнес-правило, "
        "которое нужно явно назвать.</p>",
        "<p>Верните <code>order_id</code>, <code>total_amount</code>, <code>paid_sum</code>, "
        "<code>difference</code> для заказов, где сумма успешных платежей не равна сумме заказа. "
        "Сортируйте по <code>order_id</code>.</p>",
        ["ecommerce.orders", "ecommerce.payments"],
        ["Агрегируйте payments по order_id с фильтром status = 'succeeded'.",
         "JOIN к orders.", "WHERE paid_sum <> total_amount."],
        """SELECT o.id AS order_id,
       o.total_amount,
       p.paid_sum,
       p.paid_sum - o.total_amount AS difference
FROM ecommerce.orders o
JOIN (
    SELECT order_id, sum(amount) AS paid_sum
    FROM ecommerce.payments
    WHERE status = 'succeeded'
    GROUP BY order_id
) p ON p.order_id = o.id
WHERE p.paid_sum <> o.total_amount
ORDER BY o.id""",
        "<p>Заказы без успешных платежей не попадут в результат из-за INNER JOIN. "
        "Если нужно найти и их, используйте <code>LEFT JOIN</code> и <code>COALESCE</code>.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_08_003", 8, "query",
        "Товары с низким доступным остатком",
        "Вычисляемый столбец и фильтр по нему.",
        "<p>Доступный остаток — <code>quantity - reserved</code>. В <code>WHERE</code> нельзя "
        "ссылаться на псевдоним SELECT, поэтому выражение повторяют или оборачивают в подзапрос.</p>",
        "<p>Верните <code>product_id</code>, <code>quantity</code>, <code>reserved</code>, "
        "<code>available</code> товаров, у которых доступно меньше 10 единиц. "
        "Сортируйте по <code>available</code>, затем по <code>product_id</code>.</p>",
        ["ecommerce.inventory"],
        ["available = quantity - reserved.",
         "Фильтр по выражению в WHERE.", "Сортировка по available, product_id."],
        """SELECT product_id,
       quantity,
       reserved,
       quantity - reserved AS available
FROM ecommerce.inventory
WHERE quantity - reserved < 10
ORDER BY available, product_id""",
        "<p>Если выражение используется часто, можно создать генерируемый столбец или "
        "индекс по выражению. Но сначала измерьте, нужен ли он.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_middle_08_004", 8, "query",
        "Последний статус каждого заказа",
        "DISTINCT ON.",
        "<p><code>DISTINCT ON (order_id)</code> оставляет первую строку каждой группы согласно "
        "<code>ORDER BY</code>. Это компактный способ выбрать последнюю версию.</p>",
        "<p>Верните <code>order_id</code>, <code>status</code>, <code>changed_at</code> "
        "последнего статуса каждого заказа. Сортируйте по <code>order_id</code>.</p>",
        ["ecommerce.order_status_history"],
        ["DISTINCT ON (order_id).",
         "ORDER BY order_id, changed_at DESC, id DESC.",
         "Внешний ORDER BY order_id."],
        """SELECT DISTINCT ON (order_id)
       order_id, status, changed_at
FROM ecommerce.order_status_history
ORDER BY order_id, changed_at DESC, id DESC""",
        "<p><code>DISTINCT ON</code> требует, чтобы <code>ORDER BY</code> начинался с выражений "
        "в скобках. Второй ключ <code>id</code> разрешает совпадение времени.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_08_005", 8, "query",
        "Последние оплаченные заказы клиента",
        "Запрос под индекс (customer_id, status, created_at).",
        "<p>Составной индекс работает по префиксу: сначала равенство по <code>customer_id</code> "
        "и <code>status</code>, затем сортировка по <code>created_at</code>. Такой индекс "
        "обслуживает и фильтр, и ORDER BY, и LIMIT.</p>",
        "<p>Верните <code>id</code>, <code>status</code>, <code>total_amount</code>, "
        "<code>created_at</code> последних 20 оплаченных заказов клиента 4. "
        "Сортируйте по <code>created_at DESC, id DESC</code>.</p>",
        ["ecommerce.orders"],
        ["WHERE customer_id = 4 AND status = 'paid'.",
         "ORDER BY created_at DESC, id DESC.", "LIMIT 20."],
        """SELECT id, status, total_amount, created_at
FROM ecommerce.orders
WHERE customer_id = 4
  AND status = 'paid'
ORDER BY created_at DESC, id DESC
LIMIT 20""",
        "<p>После выполнения посмотрите <code>EXPLAIN (ANALYZE, BUFFERS)</code>. На маленьких "
        "данных планировщик может выбрать Seq Scan — это нормально; важен не план сам по себе, "
        "а соответствие индекса предикату и сортировке.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_middle_08_006", 8, "query",
        "Заказы без успешной оплаты",
        "NOT EXISTS по платежам.",
        "<p>Наличие заказа не гарантирует успешную оплату. <code>NOT EXISTS</code> проверяет "
        "отсутствие успешного платежа и не зависит от NULL.</p>",
        "<p>Верните <code>id</code>, <code>status</code>, <code>total_amount</code> заказов, "
        "у которых нет успешного платежа. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.orders", "ecommerce.payments"],
        ["NOT EXISTS по payments.", "Условие status = 'succeeded'.", "Сортировка по id."],
        """SELECT o.id, o.status, o.total_amount
FROM ecommerce.orders o
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.payments p
    WHERE p.order_id = o.id AND p.status = 'succeeded'
)
ORDER BY o.id""",
        "<p>В результате будут и <code>pending</code>, и <code>cancelled</code>, и заказы с "
        "только неуспешными попытками. Это разные бизнес-случаи, но один технический признак.</p>",
        order=True,
    ),
    manual_task(
        "fintech_middle_08_007", 8, "design",
        "Идемпотентный UPSERT",
        "Повторная загрузка не должна удваивать данные.",
        "<p><code>INSERT ... ON CONFLICT</code> требует уникального ограничения. "
        "Ключ идемпотентности должен быть частью контракта, а не случайным полем.</p>",
        "<p>Спроектируйте таблицу загрузки платежей с ключом идемпотентности и операцию, "
        "которая при повторе не создаёт вторую запись. Опишите, что считается конфликтом.</p>",
        ["fintech.ingestion_batches", "fintech.transactions"],
        ["UNIQUE (idempotency_key).",
         "ON CONFLICT (idempotency_key) DO UPDATE/NOTHING.",
         "RETURNING помогает понять, была ли вставка."],
        """INSERT INTO fintech.ingestion_batches
    (id, source, started_at, finished_at, rows_ok, rows_failed, idempotency_key)
VALUES (100, 'bank', now(), now(), 10, 0, 'batch-100')
ON CONFLICT (idempotency_key) DO UPDATE
SET rows_ok = EXCLUDED.rows_ok,
    finished_at = EXCLUDED.finished_at
RETURNING id, idempotency_key;""",
        "<p>Идемпотентность — это свойство операции, а не таблицы. Нужно определить область "
        "уникальности: пакет, платёж, пара (источник, внешний id). Повтор должен либо "
        "ничего не делать, либо обновлять ту же запись.</p>",
        rubric=[
            "Есть уникальное ограничение по ключу идемпотентности.",
            "Показан ON CONFLICT и RETURNING.",
            "Определена область уникальности.",
        ],
        difficulty=3,
    ),
    manual_task(
        "ecommerce_middle_08_008", 8, "performance",
        "Индекс по внешнему ключу",
        "Почему JOIN и удаление родителя могут быть медленными.",
        "<p>PostgreSQL не создаёт индекс по внешнему ключу автоматически. Без индекса "
        "проверка ссылочной целостности при удалении родителя и JOIN по дочерней таблице "
        "требуют Seq Scan.</p>",
        "<p>Найдите внешние ключи без индекса в схеме <code>ecommerce</code> и предложите "
        "индексы. Проверьте план JOIN до и после.</p>",
        ["ecommerce.orders", "ecommerce.order_items"],
        ["Смотрите pg_constraint и pg_index.",
         "Индекс должен начинаться с колонки внешнего ключа.",
         "Проверьте EXPLAIN до/после на объёме."],
        """-- Пример: индекс под FK order_items.order_id
CREATE INDEX CONCURRENTLY ix_order_items_order_id
    ON ecommerce.order_items (order_id);

-- Проверка плана
EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM ecommerce.order_items WHERE order_id = 42;""",
        "<p>Индекс по FK ускоряет JOIN и проверку <code>ON DELETE</code>. Но не каждый FK "
        "нужен: если дочерняя таблица маленькая или запросов по ней нет, индекс только "
        "замедлит запись. Решение — по измерению.</p>",
        rubric=[
            "Найден FK без индекса.",
            "Индекс начинается с колонки FK.",
            "Есть EXPLAIN до/после и вывод о пользе.",
        ],
        difficulty=2,
    ),
]
