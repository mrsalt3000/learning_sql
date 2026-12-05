"""Задачи Junior: модули 1–4."""

from __future__ import annotations

from .tasks_common import manual_task, sql_task

TASKS = [
    # Модуль 1
    sql_task(
        "ecommerce_junior_01_001", 1, "query",
        "Активные клиенты: последние регистрации",
        "Выбрать 10 активных клиентов, зарегистрированных позже всех.",
        "<p><code>SELECT</code> выбирает столбцы, <code>WHERE</code> — строки, "
        "<code>ORDER BY</code> задаёт порядок, <code>LIMIT</code> ограничивает выборку. "
        "Для стабильного порядка при одинаковом времени добавьте уникальный <code>id</code>.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code>, <code>country</code>, "
        "<code>created_at</code> активных клиентов (<code>is_active = true</code>). "
        "Отсортируйте по <code>created_at</code> по убыванию, при равенстве — по <code>id</code> "
        "по убыванию, и оставьте 10 строк.</p>",
        ["ecommerce.customers"],
        ["Начните с <code>FROM ecommerce.customers</code>.",
         "Активность — это <code>WHERE is_active</code>.",
         "ORDER BY created_at DESC, id DESC и LIMIT 10."],
        """SELECT id, full_name, country, created_at
FROM ecommerce.customers
WHERE is_active
ORDER BY created_at DESC, id DESC
LIMIT 10""",
        "<p><code>WHERE</code> фильтрует строки до сортировки. Второй ключ сортировки "
        "делает результат детерминированным: без него две строки с одинаковым временем "
        "могут меняться местами. <code>LIMIT</code> применяется последним.</p>",
        order=True, difficulty=1,
    ),
    sql_task(
        "ecommerce_junior_01_002", 1, "query",
        "Товары среднего ценового диапазона",
        "Активные товары с ценой от 1000 до 5000.",
        "<p><code>BETWEEN</code> включает обе границы. Для числовых значений это удобно, "
        "но для времени лучше полуоткрытый интервал. <code>numeric</code> хранит деньги точно.</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>unit_price</code> активных товаров, "
        "у которых цена входит в диапазон <code>[1000, 5000]</code>. "
        "Сортируйте по цене по убыванию, затем по <code>id</code>.</p>",
        ["ecommerce.products"],
        ["Цена — <code>unit_price</code>.", "Используйте <code>BETWEEN 1000 AND 5000</code>.",
         "Не забудьте <code>is_active</code>."],
        """SELECT id, name, unit_price
FROM ecommerce.products
WHERE is_active
  AND unit_price BETWEEN 1000 AND 5000
ORDER BY unit_price DESC, id""",
        "<p>Условия в <code>WHERE</code> соединяются через <code>AND</code>. Порядок сортировки "
        "задан двумя ключами, поэтому результат воспроизводим.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_01_003", 1, "query",
        "Заказы января 2025",
        "Выбрать заказы за январь 2025 года.",
        "<p>Для <code>timestamptz</code> используйте полуоткрытый интервал "
        "<code>[2025-01-01, 2025-02-01)</code>: так в диапазон попадает последняя секунда января "
        "и не зависит от точности типа.</p>",
        "<p>Верните <code>id</code>, <code>created_at</code>, <code>total_amount</code> заказов, "
        "созданных в январе 2025 года. Сортируйте по <code>created_at</code>, затем по <code>id</code>.</p>",
        ["ecommerce.orders"],
        ["Сравнивайте с двумя границами.", "Верхняя граница — 1 февраля, не включительно.",
         "ORDER BY created_at, id."],
        """SELECT id, created_at, total_amount
FROM ecommerce.orders
WHERE created_at >= '2025-01-01'
  AND created_at <  '2025-02-01'
ORDER BY created_at, id""",
        "<p><code>BETWEEN '2025-01-01' AND '2025-01-31'</code> для <code>timestamptz</code> "
        "отбросил бы почти весь последний день: верхняя граница приводится к полуночи. "
        "Полуоткрытый интервал этой ошибки не имеет.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_01_004", 1, "query",
        "Дата регистрации клиента",
        "Показать клиентов 2025 года с датой без времени.",
        "<p>Приведение <code>timestamptz::date</code> отбрасывает время. Псевдоним "
        "<code>AS registered_on</code> задаёт имя столбца в результате — это контракт запроса.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code> и дату регистрации под именем "
        "<code>registered_on</code> для клиентов, созданных в 2025 году. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.customers"],
        ["Дата — <code>created_at::date</code>.", "Псевдоним задаётся через <code>AS</code>.",
         "Фильтр по 2025 году — полуоткрытый интервал."],
        """SELECT id, full_name, created_at::date AS registered_on
FROM ecommerce.customers
WHERE created_at >= '2025-01-01'
  AND created_at <  '2026-01-01'
ORDER BY id""",
        "<p>Приведение к <code>date</code> зависит от часового пояса сессии. В курсе сессия "
        "работает в UTC, поэтому границы однозначны.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_01_005", 1, "query",
        "Корневые категории",
        "Вывести категории верхнего уровня.",
        "<p>Иерархия хранится через <code>parent_id</code>. Корневые узлы — те, у которых "
        "<code>parent_id IS NULL</code>. Это ещё не рекурсия: мы читаем только один уровень.</p>",
        "<p>Верните <code>id</code> и <code>name</code> категорий без родителя. "
        "Сортируйте по <code>id</code>.</p>",
        ["ecommerce.categories"],
        ["Корень — <code>parent_id IS NULL</code>.", "Не используйте <code>= NULL</code>.",
         "Сортировка по id."],
        """SELECT id, name
FROM ecommerce.categories
WHERE parent_id IS NULL
ORDER BY id""",
        "<p><code>= NULL</code> никогда не бывает истинным. Для проверки отсутствия значения "
        "используется <code>IS NULL</code>.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_01_006", 1, "query",
        "Первые пять товаров по алфавиту",
        "Показать пять товаров с наименьшими названиями.",
        "<p><code>ORDER BY name</code> использует collation базы. Для точного порядка текста "
        "можно указать <code>COLLATE \"C\"</code>, но в этом задании достаточно обычной сортировки.</p>",
        "<p>Верните <code>id</code> и <code>name</code> пяти товаров с наименьшими названиями. "
        "При одинаковом названии сортируйте по <code>id</code>.</p>",
        ["ecommerce.products"],
        ["Сортировка по <code>name</code>.", "Добавьте <code>id</code> вторым ключом.",
         "<code>LIMIT 5</code>."],
        """SELECT id, name
FROM ecommerce.products
ORDER BY name, id
LIMIT 5""",
        "<p>Сортировка текста зависит от локали. Если результат должен быть одинаковым на разных "
        "серверах, фиксируйте collation явно.</p>",
        order=True,
    ),
    manual_task(
        "ecommerce_junior_01_007", 1, "design",
        "Спроектировать список желаний",
        "Таблица wishlist со связью клиент ↔ товар и датой добавления.",
        "<p>Связь M:N выражается таблицей связи. Составной первичный ключ запрещает добавить "
        "один товар одному клиенту дважды. Внешние ключи защищают от ссылок на несуществующие строки.</p>",
        "<p>Спроектируйте таблицу <code>ecommerce.wishlist</code>:</p>"
        "<ul><li><code>customer_id</code> и <code>product_id</code> — внешние ключи;</li>"
        "<li>один товар у клиента встречается не более одного раза;</li>"
        "<li><code>added_at timestamptz NOT NULL DEFAULT now()</code>;</li>"
        "<li>удобный запрос «что в списке у клиента».</li></ul>"
        "<p>Опишите DDL и объясните выбор ключа.</p>",
        ["ecommerce.customers", "ecommerce.products"],
        ["Составной PRIMARY KEY (customer_id, product_id) уже даёт уникальность.",
         "Добавьте REFERENCES на обе таблицы.",
         "Для запроса по клиенту составной PK работает как индекс по префиксу."],
        """CREATE TABLE ecommerce.wishlist (
    customer_id integer NOT NULL REFERENCES ecommerce.customers(id),
    product_id  integer NOT NULL REFERENCES ecommerce.products(id),
    added_at    timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (customer_id, product_id)
);""",
        "<p>Составной PK закрывает и уникальность, и поиск по <code>customer_id</code>. "
        "Отдельный индекс по <code>product_id</code> нужен только если появится запрос "
        "«кто добавил этот товар».</p>",
        rubric=[
            "Есть оба внешних ключа.",
            "Уникальность пары обеспечена ограничением, а не логикой приложения.",
            "Объяснено, зачем нужен (или не нужен) отдельный индекс.",
        ],
        difficulty=2,
    ),
    manual_task(
        "ecommerce_junior_01_008", 1, "performance",
        "Диагностика SELECT * без сортировки",
        "Почему запрос «первые 100 заказов» нестабилен и дорог.",
        "<p><code>SELECT *</code> читает все столбцы, а <code>LIMIT</code> без "
        "<code>ORDER BY</code> не определяет, какие именно строки вернутся. План может быть "
        "Seq Scan, и это нормально для такого запроса — но результат не воспроизводим.</p>",
        "<p>Запрос:</p><pre><code>SELECT * FROM ecommerce.orders LIMIT 100;</code></pre>"
        "<p>Объясните: почему результат может меняться между запусками, почему это мешает "
        "пагинации и что нужно изменить, если нужны «последние 100 заказов».</p>",
        ["ecommerce.orders"],
        ["Порядок строк в таблице не является контрактом.",
         "LIMIT применяется после необязательной сортировки.",
         "Для «последних» нужен ORDER BY created_at DESC, id DESC."],
        """SELECT id, status, total_amount, created_at
FROM ecommerce.orders
ORDER BY created_at DESC, id DESC
LIMIT 100;""",
        "<p><b>Что не так:</b> нет порядка и нет явного списка столбцов. <b>Исправление:</b> "
        "стабильный <code>ORDER BY</code>, только нужные столбцы. <b>Цена:</b> сортировка "
        "может потребовать индекса <code>(created_at DESC, id DESC)</code>, если запрос частый.</p>",
        rubric=[
            "Объяснена нестабильность LIMIT без ORDER BY.",
            "Предложен стабильный порядок и явный список столбцов.",
            "Упомянута цена сортировки или индекс.",
        ],
        difficulty=2,
    ),

    # Модуль 2
    sql_task(
        "ecommerce_junior_02_001", 2, "query",
        "Клиенты без последнего IP",
        "Найти клиентов, у которых last_ip не заполнен.",
        "<p><code>NULL</code> — отсутствие значения. Проверка <code>last_ip = NULL</code> "
        "даёт <code>NULL</code>, поэтому используется <code>IS NULL</code>.</p>",
        "<p>Верните <code>id</code> и <code>full_name</code> клиентов, у которых "
        "<code>last_ip IS NULL</code>. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.customers"],
        ["Не сравнивайте с NULL через <code>=</code>.", "Используйте <code>IS NULL</code>.",
         "Сортировка по id."],
        """SELECT id, full_name
FROM ecommerce.customers
WHERE last_ip IS NULL
ORDER BY id""",
        "<p>Трёхзначная логика: <code>NULL = NULL</code> не истинно. <code>IS NULL</code> — "
        "единственный корректный предикат проверки отсутствия.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_02_002", 2, "query",
        "Заказы без отметки оплаты",
        "Показать заказы, у которых paid_at пуст.",
        "<p><code>paid_at IS NULL</code> означает, что оплата не зафиксирована. Это не то же "
        "самое, что статус <code>pending</code>: статус — бизнес-состояние, отметка — факт.</p>",
        "<p>Верните <code>id</code>, <code>status</code>, <code>created_at</code> заказов с "
        "<code>paid_at IS NULL</code>. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.orders"],
        ["Проверка — <code>paid_at IS NULL</code>.", "Не фильтруйте по статусу.",
         "Сортировка по id."],
        """SELECT id, status, created_at
FROM ecommerce.orders
WHERE paid_at IS NULL
ORDER BY id""",
        "<p>В данных есть и <code>pending</code>, и <code>cancelled</code> заказы без оплаты. "
        "Если бизнес-вопрос «какие заказы ждут оплаты», одного <code>IS NULL</code> мало — "
        "нужен ещё статус.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_02_003", 2, "query",
        "Поиск ноутбуков без учёта регистра",
        "Найти товары, в названии которых есть «ноутбук».",
        "<p><code>LIKE</code> чувствителен к регистру, <code>ILIKE</code> — нет. "
        "Шаблон <code>%ноутбук%</code> означает «любые символы до и после».</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>unit_price</code> товаров, "
        "в названии которых встречается «ноутбук» без учёта регистра. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.products"],
        ["Используйте <code>ILIKE</code>.", "Шаблон — <code>'%ноутбук%'</code>.",
         "Сортировка по id."],
        """SELECT id, name, unit_price
FROM ecommerce.products
WHERE name ILIKE '%ноутбук%'
ORDER BY id""",
        "<p><code>ILIKE</code> удобен, но для больших таблиц нужен trigram-индекс "
        "(<code>pg_trgm</code>), иначе будет Seq Scan. Это тема модуля 11.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_02_004", 2, "query",
        "Заказы по дням января",
        "Посчитать количество заказов на каждый день января 2025.",
        "<p><code>date_trunc</code> и приведение к <code>date</code> дают календарный день. "
        "Группировка по дню — это агрегация, но пока без JOIN.</p>",
        "<p>Верните <code>day</code> и <code>orders</code> — количество заказов за каждый день "
        "января 2025. Сортируйте по <code>day</code>.</p>",
        ["ecommerce.orders"],
        ["Приведите <code>created_at::date</code>.", "Сгруппируйте по этому выражению.",
         "COUNT(*) даёт количество заказов."],
        """SELECT created_at::date AS day, count(*) AS orders
FROM ecommerce.orders
WHERE created_at >= '2025-01-01'
  AND created_at <  '2025-02-01'
GROUP BY created_at::date
ORDER BY day""",
        "<p>В результате будут только дни с заказами. Если нужен полный календарь, "
        "понадобится <code>generate_series</code> и <code>LEFT JOIN</code> (модуль 7).</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_02_005", 2, "query",
        "Страны клиентов без повторов",
        "Вывести уникальные страны клиентов.",
        "<p><code>DISTINCT</code> убирает одинаковые строки результата. Для одного столбца "
        "это эквивалентно <code>GROUP BY</code>, но короче.</p>",
        "<p>Верните уникальные значения <code>country</code> клиентов, отсортированные по возрастанию.</p>",
        ["ecommerce.customers"],
        ["Используйте <code>SELECT DISTINCT country</code>.", "Сортировка по country."],
        """SELECT DISTINCT country
FROM ecommerce.customers
ORDER BY country""",
        "<p><code>DISTINCT</code> применяется ко всей строке SELECT, а не к одному столбцу. "
        "Если добавить второй столбец, уникальность станет парной.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_02_006", 2, "query",
        "Keyset-пагинация заказов",
        "Следующие 20 заказов после позиции (2024-06-01, id 50).",
        "<p>Keyset-пагинация сравнивает пару <code>(created_at, id)</code> с последней "
        "просмотренной строкой. Она не читает и не выбрасывает предыдущие строки, в отличие "
        "от растущего <code>OFFSET</code>.</p>",
        "<p>Верните <code>id</code>, <code>created_at</code> следующих 20 заказов в порядке "
        "убывания после позиции <code>created_at = '2024-06-01 00:00+00'</code>, "
        "<code>id = 50</code>. Используйте сравнение строк.</p>",
        ["ecommerce.orders"],
        ["Сравнивайте кортеж: <code>(created_at, id) &lt; (...)</code>.",
         "Порядок — <code>DESC, DESC</code>.", "Ограничение — 20."],
        """SELECT id, created_at
FROM ecommerce.orders
WHERE (created_at, id) < ('2024-06-01 00:00+00'::timestamptz, 50)
ORDER BY created_at DESC, id DESC
LIMIT 20""",
        "<p>Сравнение кортежей в PostgreSQL лексикографическое: сначала время, затем id. "
        "Это ровно тот порядок, который задан в <code>ORDER BY</code>.</p>",
        order=True,
        difficulty=2,
    ),
    manual_task(
        "ecommerce_junior_02_007", 2, "design",
        "Ограничения для адресов",
        "Один адрес доставки по умолчанию на клиента.",
        "<p>Уникальность с условием выражается частичным уникальным индексом. "
        "<code>UNIQUE (customer_id) WHERE is_default</code> разрешает много обычных адресов, "
        "но только один адрес доставки по умолчанию.</p>",
        "<p>Предложите DDL для <code>ecommerce.addresses</code>, который гарантирует:</p>"
        "<ul><li>у клиента не более одного адреса доставки по умолчанию;</li>"
        "<li><code>kind</code> принимает только <code>shipping</code> или <code>billing</code>;</li>"
        "<li>страна — две буквы.</li></ul>",
        ["ecommerce.addresses"],
        ["Частичный уникальный индекс: <code>CREATE UNIQUE INDEX ... WHERE ...</code>.",
         "CHECK для kind и длины country.", "Обычный UNIQUE (customer_id) здесь слишком строг."],
        """CREATE UNIQUE INDEX uq_addresses_default_shipping
    ON ecommerce.addresses (customer_id)
    WHERE kind = 'shipping' AND is_default;

ALTER TABLE ecommerce.addresses
    ADD CONSTRAINT ck_addresses_kind
    CHECK (kind IN ('shipping', 'billing'));

ALTER TABLE ecommerce.addresses
    ADD CONSTRAINT ck_addresses_country
    CHECK (country ~ '^[A-Z]{2}$');""",
        "<p>Частичный индекс — ограничение, а не просто ускорение: он запрещает вторую строку, "
        "удовлетворяющую условию. Проверка формата страны через регулярное выражение "
        "зависит от collation и регистра.</p>",
        rubric=[
            "Использован частичный уникальный индекс, а не UNIQUE по одному customer_id.",
            "Есть CHECK на kind.",
            "Есть ограничение формата страны.",
        ],
        difficulty=2,
    ),
    manual_task(
        "ecommerce_junior_02_008", 2, "performance",
        "NOT IN и NULL",
        "Почему анти-join через NOT IN может вернуть пустой результат.",
        "<p><code>NOT IN (subquery)</code> разворачивается в серию сравнений "
        "<code>&lt;&gt; value</code>. Если подзапрос вернул NULL, сравнение даёт "
        "<code>NULL</code>, и условие никогда не становится истинным.</p>",
        "<p>Запрос должен вернуть клиентов без отменённых заказов:</p>"
        "<pre><code>SELECT id FROM ecommerce.customers\n"
        "WHERE id NOT IN (SELECT customer_id FROM ecommerce.orders WHERE status = 'cancelled');</code></pre>"
        "<p>Объясните риск и перепишите запрос безопасно.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["В orders.customer_id нет NULL, но привычка опасна.",
         "NOT EXISTS не зависит от NULL в подзапросе.",
         "Сравните планы и результат."],
        """SELECT c.id
FROM ecommerce.customers c
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.orders o
    WHERE o.customer_id = c.id AND o.status = 'cancelled'
)
ORDER BY c.id;""",
        "<p><b>Риск:</b> если <code>customer_id</code> станет nullable или подзапрос вернёт NULL, "
        "<code>NOT IN</code> даст пусто. <b>Исправление:</b> <code>NOT EXISTS</code>. "
        "<b>Проверка:</b> результат должен совпасть с ожидаемым множеством клиентов.</p>",
        rubric=[
            "Объяснена трёхзначная логика NOT IN.",
            "Предложен NOT EXISTS (или NOT IN с явным исключением NULL).",
            "Проверена эквивалентность результата.",
        ],
        difficulty=2,
    ),

    # Модуль 3
    sql_task(
        "ecommerce_junior_03_001", 3, "query",
        "Выручка и число заказов по статусам",
        "Агрегировать заказы по статусу.",
        "<p><code>GROUP BY</code> схлопывает строки в группы, агрегаты считают по каждой группе. "
        "В SELECT можно использовать группирующие столбцы и агрегаты.</p>",
        "<p>Верните <code>status</code>, <code>orders</code> (количество) и <code>revenue</code> "
        "(сумма <code>total_amount</code>, округлённая до копеек) по каждому статусу. "
        "Сортируйте по <code>revenue</code> по убыванию, затем по <code>status</code>.</p>",
        ["ecommerce.orders"],
        ["Группировка по <code>status</code>.", "SUM(total_amount), COUNT(*).",
         "ROUND(..., 2)."],
        """SELECT status,
       count(*) AS orders,
       round(sum(total_amount), 2) AS revenue
FROM ecommerce.orders
GROUP BY status
ORDER BY revenue DESC, status""",
        "<p><code>count(*)</code> считает строки, <code>sum</code> — значения. "
        "<code>round</code> нужен, чтобы <code>numeric</code> не показывал лишние знаки.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_03_002", 3, "query",
        "Клиенты без заказов",
        "LEFT JOIN и подсчёт заказов, включая ноль.",
        "<p><code>LEFT JOIN</code> сохраняет всех клиентов. <code>count(o.id)</code> считает "
        "только не-NULL значения и даёт 0 для клиентов без заказов; <code>count(*)</code> дал бы 1.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code>, <code>orders</code> для всех клиентов, "
        "включая тех, у кого заказов нет. Сортируйте по количеству заказов, затем по <code>id</code>.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["LEFT JOIN orders ON customer_id = customers.id.",
         "COUNT(o.id), а не COUNT(*).", "Сортировка по orders, id."],
        """SELECT c.id, c.full_name, count(o.id) AS orders
FROM ecommerce.customers c
LEFT JOIN ecommerce.orders o ON o.customer_id = c.id
GROUP BY c.id, c.full_name
ORDER BY orders, c.id""",
        "<p>Если перенести условие на правую таблицу в <code>WHERE</code>, "
        "<code>LEFT JOIN</code> выродится в <code>INNER</code>. Условие соединения "
        "должно оставаться в <code>ON</code>.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_03_003", 3, "query",
        "Средний чек по месяцам 2025",
        "Помесячное количество заказов и средний чек.",
        "<p><code>date_trunc('month', ...)</code> приводит время к началу месяца. "
        "Средний чек — это <code>avg(total_amount)</code>, а не среднее по позициям.</p>",
        "<p>Верните <code>month</code>, <code>orders</code>, <code>avg_total</code> за 2025 год. "
        "Сортируйте по <code>month</code>.</p>",
        ["ecommerce.orders"],
        ["Фильтр по 2025 году — полуоткрытый интервал.",
         "Группировка по <code>date_trunc('month', created_at)</code>.",
         "ROUND(AVG(total_amount), 2)."],
        """SELECT date_trunc('month', created_at) AS month,
       count(*) AS orders,
       round(avg(total_amount), 2) AS avg_total
FROM ecommerce.orders
WHERE created_at >= '2025-01-01'
  AND created_at <  '2026-01-01'
GROUP BY date_trunc('month', created_at)
ORDER BY month""",
        "<p>Среднее по заказам и среднее по позициям — разные метрики. Здесь зерно — заказ, "
        "поэтому <code>avg(total_amount)</code> корректен.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_03_004", 3, "query",
        "Топ-5 товаров по выручке",
        "Соединить позиции заказов с товарами и просуммировать.",
        "<p>Выручка позиции — <code>quantity * unit_price</code>. Историческая цена хранится "
        "в <code>order_items</code>, поэтому текущая цена товара не переписывает прошлую выручку.</p>",
        "<p>Верните <code>product_id</code>, <code>name</code>, <code>revenue</code> пяти товаров "
        "с наибольшей выручкой по оплаченным и доставленным заказам. Сортируйте по выручке "
        "по убыванию, затем по <code>product_id</code>.</p>",
        ["ecommerce.order_items", "ecommerce.products", "ecommerce.orders"],
        ["JOIN по product_id и orders.", "Фильтр статусов paid/delivered.",
         "SUM(quantity * unit_price); GROUP BY product_id, name; LIMIT 5."],
        """SELECT p.id AS product_id, p.name,
       round(sum(oi.quantity * oi.unit_price), 2) AS revenue
FROM ecommerce.order_items oi
JOIN ecommerce.orders o
  ON o.id = oi.order_id
 AND o.status IN ('paid', 'delivered')
JOIN ecommerce.products p ON p.id = oi.product_id
GROUP BY p.id, p.name
ORDER BY revenue DESC, product_id
LIMIT 5""",
        "<p>Группировка по <code>p.id</code> и <code>p.name</code> корректна, потому что "
        "<code>id</code> — первичный ключ. PostgreSQL не требует функционально зависимые "
        "столбцы в GROUP BY, но явное указание понятнее.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_03_005", 3, "query",
        "Выручка по категориям без двойного счёта",
        "M:N товар ↔ категория требует предварительной агрегации.",
        "<p>Товар может входить в несколько категорий. Если соединить позиции напрямую с "
        "<code>product_categories</code>, выручка товара умножится на число категорий. "
        "Сначала агрегируйте до товара, затем соединяйте с категориями.</p>",
        "<p>Верните <code>category_id</code>, <code>category_name</code>, <code>revenue</code> "
        "по категориям для оплаченных и доставленных заказов. Сортируйте по выручке "
        "по убыванию, затем по <code>category_id</code>.</p>",
        ["ecommerce.order_items", "ecommerce.product_categories", "ecommerce.categories",
         "ecommerce.orders"],
        ["Сначала CTE: выручка по product_id с фильтром статусов.",
         "Затем JOIN к product_categories и categories.",
         "Суммируйте уже агрегированную выручку."],
        """WITH product_revenue AS (
    SELECT oi.product_id,
           sum(oi.quantity * oi.unit_price) AS revenue
    FROM ecommerce.order_items oi
    JOIN ecommerce.orders o
      ON o.id = oi.order_id
     AND o.status IN ('paid', 'delivered')
    GROUP BY oi.product_id
)
SELECT c.id AS category_id,
       c.name AS category_name,
       round(sum(pr.revenue), 2) AS revenue
FROM product_revenue pr
JOIN ecommerce.product_categories pc ON pc.product_id = pr.product_id
JOIN ecommerce.categories c ON c.id = pc.category_id
GROUP BY c.id, c.name
ORDER BY revenue DESC, category_id""",
        "<p>Предварительная агрегация фиксирует зерно: одна строка на товар. "
        "После JOIN к категориям выручка товара распределяется по категориям, но не удваивается.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_junior_03_006", 3, "query",
        "Сколько клиентов получили доставку",
        "COUNT(DISTINCT customer_id) по доставленным заказам.",
        "<p><code>COUNT(DISTINCT ...)</code> считает уникальные значения. Один клиент может "
        "иметь несколько доставленных заказов, но должен посчитаться один раз.</p>",
        "<p>Верните одно значение <code>customers</code> — количество уникальных клиентов "
        "с хотя бы одним заказом в статусе <code>delivered</code>.</p>",
        ["ecommerce.orders"],
        ["Фильтр по статусу.", "<code>COUNT(DISTINCT customer_id)</code>."],
        """SELECT count(DISTINCT customer_id) AS customers
FROM ecommerce.orders
WHERE status = 'delivered'""",
        "<p><code>COUNT(*)</code> посчитал бы заказы, а не клиентов. Это типичная ошибка "
        "при смене зерна.</p>",
    ),
    manual_task(
        "ecommerce_junior_03_007", 3, "design",
        "Гранулярность позиций заказа",
        "Одна строка на товар в заказе или несколько?",
        "<p>Гранулярность таблицы определяет, какие ограничения возможны. Если одна строка — "
        "это «товар в заказе», пара <code>(order_id, product_id)</code> уникальна. Если разрешены "
        "разные партии с разной ценой, уникальность пары неверна.</p>",
        "<p>Предложите ограничения для <code>ecommerce.order_items</code> и объясните, "
        "какой бизнес-контракт они фиксируют. Рассмотрите оба варианта.</p>",
        ["ecommerce.order_items"],
        ["UNIQUE (order_id, product_id) запрещает две строки одного товара.",
         "Если нужны партии, уникальным должен быть другой ключ.",
         "Проверьте, не ломает ли ограничение существующие данные."],
        """-- Вариант 1: один товар — одна строка заказа
ALTER TABLE ecommerce.order_items
    ADD CONSTRAINT uq_order_items_order_product
    UNIQUE (order_id, product_id);

-- Вариант 2: партии разрешены, уникален суррогатный id
-- UNIQUE (order_id, product_id) не добавляем.""",
        "<p>Ограничение — это записанный бизнес-контракт. Если заказ может содержать один товар "
        "двумя строками (разные цены/партии), уникальность пары запретит корректные данные. "
        "Выбор зависит от модели, а не от удобства.</p>",
        rubric=[
            "Сформулирован бизнес-контракт, а не только DDL.",
            "Рассмотрены оба варианта гранулярности.",
            "Учтена проверка существующих данных.",
        ],
        difficulty=2,
    ),
    manual_task(
        "ecommerce_junior_03_008", 3, "performance",
        "Сумма после JOIN: двойной счёт",
        "Почему выручка завышена и как это исправить.",
        "<p>JOIN «заказ → позиции → категории» размножает строки. Если суммировать "
        "<code>orders.total_amount</code> после такого JOIN, каждая позиция умножит сумму заказа.</p>",
        "<p>Запрос:</p><pre><code>SELECT c.name, sum(o.total_amount)\n"
        "FROM ecommerce.orders o\n"
        "JOIN ecommerce.order_items oi ON oi.order_id = o.id\n"
        "JOIN ecommerce.products p ON p.id = oi.product_id\n"
        "JOIN ecommerce.product_categories pc ON pc.product_id = p.id\n"
        "JOIN ecommerce.categories c ON c.id = pc.category_id\n"
        "GROUP BY c.name;</code></pre>"
        "<p>Объясните, почему сумма неверна, и предложите корректный вариант.</p>",
        ["ecommerce.orders", "ecommerce.order_items", "ecommerce.product_categories"],
        ["Суммируйте позиции, а не заказы.", "Сначала агрегируйте до product_id.",
         "Проверьте сумму по всем категориям против общей выручки."],
        """WITH product_revenue AS (
    SELECT oi.product_id,
           sum(oi.quantity * oi.unit_price) AS revenue
    FROM ecommerce.order_items oi
    GROUP BY oi.product_id
)
SELECT c.name AS category_name,
       round(sum(pr.revenue), 2) AS revenue
FROM product_revenue pr
JOIN ecommerce.product_categories pc ON pc.product_id = pr.product_id
JOIN ecommerce.categories c ON c.id = pc.category_id
GROUP BY c.name
ORDER BY revenue DESC;""",
        "<p><b>Ошибка:</b> <code>sum(o.total_amount)</code> после JOIN считает заказ столько раз, "
        "сколько у него позиций и категорий. <b>Исправление:</b> сумма по позициям после "
        "предварительной агрегации. <b>Проверка:</b> сумма по категориям может превышать общую "
        "выручку, если товар в нескольких категориях — это уже другое зерно.</p>",
        rubric=[
            "Объяснено размножение строк.",
            "Суммируются позиции, а не заказы.",
            "Учтено, что M:N распределяет выручку по категориям.",
        ],
        difficulty=2,
    ),

    # Модуль 4
    sql_task(
        "ecommerce_junior_04_001", 4, "query",
        "Клиенты без единого заказа",
        "Анти-join через NOT EXISTS.",
        "<p><code>NOT EXISTS</code> проверяет отсутствие связанной строки и не размножает результат. "
        "Это безопасная замена <code>NOT IN</code> при возможном NULL.</p>",
        "<p>Верните <code>id</code>, <code>full_name</code> клиентов, у которых нет заказов. "
        "Сортируйте по <code>id</code>.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["Коррелированный подзапрос по customer_id.", "NOT EXISTS.",
         "Сортировка по id."],
        """SELECT c.id, c.full_name
FROM ecommerce.customers c
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.orders o WHERE o.customer_id = c.id
)
ORDER BY c.id""",
        "<p><code>LEFT JOIN ... WHERE o.id IS NULL</code> даёт тот же результат, но "
        "<code>NOT EXISTS</code> точнее выражает намерение и обычно не хуже по плану.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_04_002", 4, "query",
        "Товары без продаж",
        "Найти товары, которые ни разу не заказывали.",
        "<p>Анти-join по <code>order_items</code>. Товар может быть активным, но не продаваться — "
        "это нормальное состояние, а не ошибка данных.</p>",
        "<p>Верните <code>id</code>, <code>name</code> товаров, отсутствующих в "
        "<code>order_items</code>. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.products", "ecommerce.order_items"],
        ["NOT EXISTS по product_id.", "Сортировка по id."],
        """SELECT p.id, p.name
FROM ecommerce.products p
WHERE NOT EXISTS (
    SELECT 1 FROM ecommerce.order_items oi WHERE oi.product_id = p.id
)
ORDER BY p.id""",
        "<p>В данных есть товары 59 и 60 без продаж. Это граничный пример, который ломает "
        "наивный INNER JOIN.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_04_003", 4, "query",
        "Заказы выше среднего",
        "Скалярный подзапрос в WHERE.",
        "<p>Скалярный подзапрос возвращает одно значение и может использоваться в сравнении. "
        "Он вычисляется один раз, если не коррелирован.</p>",
        "<p>Верните <code>id</code>, <code>total_amount</code> заказов с суммой выше средней "
        "по всем заказам. Сортируйте по сумме по убыванию, затем по <code>id</code>.</p>",
        ["ecommerce.orders"],
        ["Среднее — <code>(SELECT avg(total_amount) FROM ...)</code>.",
         "Сравнение в WHERE.", "Сортировка по сумме DESC, id."],
        """SELECT id, total_amount
FROM ecommerce.orders
WHERE total_amount > (SELECT avg(total_amount) FROM ecommerce.orders)
ORDER BY total_amount DESC, id""",
        "<p>Среднее считается по всем заказам, включая отменённые. Если бизнес-определение "
        "исключает отмены, подзапрос должен содержать тот же фильтр.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_junior_04_004", 4, "query",
        "Последний заказ каждого клиента",
        "Коррелированный подзапрос с LIMIT 1.",
        "<p>Скалярный подзапрос может вернуть строку из двух столбцов, и её можно сравнить "
        "с кортежем. Это один из способов выбрать последнюю строку без оконных функций.</p>",
        "<p>Верните <code>customer_id</code>, <code>last_order_id</code>, <code>last_created_at</code> "
        "для каждого клиента с заказами. Сортируйте по <code>customer_id</code>.</p>",
        ["ecommerce.customers", "ecommerce.orders"],
        ["Сравнивайте <code>(o.created_at, o.id)</code> с подзапросом.",
         "В подзапросе ORDER BY ... DESC, id DESC LIMIT 1.",
         "Сортировка по customer_id."],
        """SELECT c.id AS customer_id,
       o.id AS last_order_id,
       o.created_at AS last_created_at
FROM ecommerce.customers c
JOIN ecommerce.orders o ON o.customer_id = c.id
WHERE (o.created_at, o.id) = (
    SELECT o2.created_at, o2.id
    FROM ecommerce.orders o2
    WHERE o2.customer_id = c.id
    ORDER BY o2.created_at DESC, o2.id DESC
    LIMIT 1
)
ORDER BY c.id""",
        "<p>Кортежное сравнение корректно обрабатывает совпадение времени: вторым ключом "
        "выступает <code>id</code>. Альтернатива — <code>DISTINCT ON</code> или оконная функция.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_junior_04_005", 4, "query",
        "Заказы с расхождением суммы",
        "Сверить total_amount с суммой позиций.",
        "<p>Денежные инварианты проверяются точным сравнением <code>numeric</code>. "
        "Расхождение — это ошибка данных или неверно выбранное зерно.</p>",
        "<p>Верните <code>id</code>, <code>total_amount</code>, <code>items_total</code>, "
        "<code>difference</code> для заказов, где сумма заказа не равна сумме позиций. "
        "Сортируйте по <code>id</code>.</p>",
        ["ecommerce.orders", "ecommerce.order_items"],
        ["Сначала агрегируйте позиции по order_id.", "JOIN к orders.",
         "WHERE total_amount <> items_total."],
        """SELECT o.id,
       o.total_amount,
       x.items_total,
       o.total_amount - x.items_total AS difference
FROM ecommerce.orders o
JOIN (
    SELECT order_id, sum(quantity * unit_price) AS items_total
    FROM ecommerce.order_items
    GROUP BY order_id
) x ON x.order_id = o.id
WHERE o.total_amount <> x.items_total
ORDER BY o.id""",
        "<p>В данных намеренно есть один заказ с расхождением. Такой запрос — основа "
        "data-quality проверки: он должен возвращать пусто в здоровой базе.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_junior_04_006", 4, "query",
        "Неактивные товары на складе",
        "Найти неактивные товары с положительным остатком.",
        "<p>Состояние товара и остаток — разные таблицы. JOIN нужен, чтобы ответить на "
        "бизнес-вопрос «что лежит на складе, но не продаётся».</p>",
        "<p>Верните <code>id</code>, <code>name</code>, <code>quantity</code> неактивных товаров "
        "с остатком больше нуля. Сортируйте по <code>id</code>.</p>",
        ["ecommerce.products", "ecommerce.inventory"],
        ["JOIN по product_id.", "WHERE NOT is_active AND quantity > 0.", "Сортировка по id."],
        """SELECT p.id, p.name, i.quantity
FROM ecommerce.products p
JOIN ecommerce.inventory i ON i.product_id = p.id
WHERE NOT p.is_active
  AND i.quantity > 0
ORDER BY p.id""",
        "<p><code>NOT is_active</code> эквивалентно <code>is_active = false</code>, но "
        "короче. Для nullable-колонки такое сокращение опасно: <code>NOT NULL</code> даёт NULL.</p>",
        order=True,
    ),
    manual_task(
        "ecommerce_junior_04_007", 4, "design",
        "Безопасное удаление клиента",
        "Soft delete вместо физического DELETE.",
        "<p>Физическое удаление ломает исторические отчёты и внешние ключи. Soft delete "
        "добавляет <code>deleted_at</code>, фильтр в запросах и частичный индекс.</p>",
        "<p>Предложите схему soft delete для <code>ecommerce.customers</code> и правила, "
        "которые не позволят случайно показать удалённых клиентов. Опишите миграцию.</p>",
        ["ecommerce.customers"],
        ["Добавьте <code>deleted_at timestamptz</code>.",
         "Частичный индекс по активным строкам.",
         "Опишите, как приложение и отчёты фильтруют deleted_at."],
        """ALTER TABLE ecommerce.customers
    ADD COLUMN deleted_at timestamptz;

CREATE INDEX ix_customers_active
    ON ecommerce.customers (id)
    WHERE deleted_at IS NULL;

-- Удаление
UPDATE ecommerce.customers
SET deleted_at = now()
WHERE id = 42 AND deleted_at IS NULL;""",
        "<p>Soft delete — это контракт, а не только колонка. Нужно правило «все обычные запросы "
        "фильтруют <code>deleted_at IS NULL</code>», представление для активных клиентов и "
        "политика очистки/анонимизации по закону.</p>",
        rubric=[
            "Добавлена колонка deleted_at.",
            "Есть правило фильтрации и частичный индекс.",
            "Описаны миграция и риск забыть фильтр.",
        ],
        difficulty=2,
    ),
    manual_task(
        "ecommerce_junior_04_008", 4, "performance",
        "UPDATE без WHERE",
        "Почему массовое изменение опасно и как его ограничить.",
        "<p><code>UPDATE</code> без <code>WHERE</code> меняет все строки, блокирует их и "
        "пишет WAL на весь объём. Ошибка обнаруживается после коммита, а откат может быть дорогим.</p>",
        "<p>Запрос:</p><pre><code>UPDATE ecommerce.products SET unit_price = unit_price * 0.9;</code></pre>"
        "<p>Опишите безопасный порядок: предпросмотр, границы, батчи, проверка и откат.</p>",
        ["ecommerce.products"],
        ["Сначала SELECT с тем же WHERE и count(*).",
         "Ограничьте набор по id или категории.",
         "Батчи по 1000–5000 строк в отдельных транзакциях."],
        """-- 1. Предпросмотр
SELECT count(*), min(id), max(id)
FROM ecommerce.products
WHERE is_active AND id BETWEEN 1 AND 20;

-- 2. Изменение ограниченного набора
BEGIN;
UPDATE ecommerce.products
SET unit_price = round(unit_price * 0.9, 2)
WHERE is_active AND id BETWEEN 1 AND 20
RETURNING id, unit_price;
COMMIT;""",
        "<p><b>Порядок:</b> предпросмотр → границы → транзакция → RETURNING → проверка. "
        "<b>Батчи</b> уменьшают блокировки и размер WAL. <b>Откат</b> — либо обратное "
        "арифметическое действие, либо восстановление из backup, если данные уже потеряны.</p>",
        rubric=[
            "Есть предпросмотр с count(*) и границами.",
            "Изменение ограничено, а не «вся таблица».",
            "Упомянуты батчи и проверка результата.",
        ],
        difficulty=2,
    ),
]
