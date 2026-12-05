"""Задачи Senior: модули 9–12."""

from __future__ import annotations

from .tasks_common import manual_task, sql_task

TASKS = [
    # Модуль 9
    sql_task(
        "hr_senior_09_001", 9, "query",
        "Пересекающиеся интервалы занятости",
        "Найти нарушения историчности.",
        "<p>Интервалы <code>[valid_from, valid_to)</code> одного сотрудника не должны "
        "пересекаться. Пересечение проверяется сравнением границ, а не только равенством дат.</p>",
        "<p>Верните <code>employee_id</code>, <code>first_id</code>, <code>second_id</code>, "
        "<code>overlap_start</code>, <code>overlap_end</code> для пар пересекающихся интервалов. "
        "Сортируйте по <code>employee_id</code>, <code>first_id</code>, <code>second_id</code>.</p>",
        ["hr.employment_history"],
        ["Self-join по employee_id с e1.id < e2.id.",
         "Пересечение: e1.valid_from < COALESCE(e2.valid_to, 'infinity').",
         "Границы пересечения — GREATEST/LEAST."],
        """SELECT e1.employee_id,
       e1.id AS first_id,
       e2.id AS second_id,
       greatest(e1.valid_from, e2.valid_from) AS overlap_start,
       least(coalesce(e1.valid_to, 'infinity'::date),
             coalesce(e2.valid_to, 'infinity'::date)) AS overlap_end
FROM hr.employment_history e1
JOIN hr.employment_history e2
  ON e1.employee_id = e2.employee_id
 AND e1.id < e2.id
WHERE e1.valid_from < coalesce(e2.valid_to, 'infinity'::date)
  AND e2.valid_from < coalesce(e1.valid_to, 'infinity'::date)
ORDER BY e1.employee_id, e1.id, e2.id""",
        "<p>В корректных данных результат пуст. Если строки появились — это ошибка модели "
        "или загрузки. Ограничение <code>EXCLUDE USING gist</code> предотвращает такое "
        "состояние на уровне БД.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "hr_senior_09_002", 9, "query",
        "Пропуски в истории ставок",
        "LAG по интервалам действия ставки.",
        "<p>История ставок должна покрывать время без разрывов. <code>LAG(valid_to)</code> "
        "показывает конец предыдущего интервала; разрыв — когда следующий <code>valid_from</code> "
        "позже него.</p>",
        "<p>Верните <code>employee_id</code>, <code>prev_to</code>, <code>valid_from</code>, "
        "<code>gap_days</code> для разрывов в истории ставок. Сортируйте по "
        "<code>employee_id</code>, <code>valid_from</code>.</p>",
        ["hr.salary_history"],
        ["LAG(valid_to) OVER (PARTITION BY employee_id ORDER BY valid_from).",
         "Сравните valid_from > prev_to.", "Разница дат даёт gap_days."],
        """WITH s AS (
    SELECT employee_id,
           valid_from,
           valid_to,
           lag(valid_to) OVER (
               PARTITION BY employee_id ORDER BY valid_from
           ) AS prev_to
    FROM hr.salary_history
)
SELECT employee_id,
       prev_to,
       valid_from,
       valid_from - prev_to AS gap_days
FROM s
WHERE prev_to IS NOT NULL
  AND valid_from > prev_to
ORDER BY employee_id, valid_from""",
        "<p>Открытый интервал <code>valid_to IS NULL</code> означает «действует сейчас». "
        "Разрыв после закрытого интервала — это отсутствие ставки, а не открытый интервал.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "hr_senior_09_003", 9, "query",
        "Списания часов в нерабочие дни",
        "Сверить time_entries с work_calendar.",
        "<p>Производственный календарь задаёт рабочие дни и плановые часы. Списание в день, "
        "который не является рабочим, — аномалия, если это не сверхурочные.</p>",
        "<p>Верните <code>employee_id</code>, <code>work_date</code>, <code>hours</code>, "
        "<code>entry_type</code> для списаний в нерабочие дни. Сортируйте по "
        "<code>work_date</code>, <code>employee_id</code>.</p>",
        ["hr.time_entries", "hr.work_calendar"],
        ["JOIN по work_date = day.", "WHERE NOT is_working.",
         "Сортировка по дате и сотруднику."],
        """SELECT te.employee_id, te.work_date, te.hours, te.entry_type
FROM hr.time_entries te
JOIN hr.work_calendar c ON c.day = te.work_date
WHERE NOT c.is_working
ORDER BY te.work_date, te.employee_id""",
        "<p>Сверхурочные в выходной могут быть законны. Поэтому запрос — диагностика, "
        "а не автоматическое нарушение: решение зависит от <code>entry_type</code> и политики.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "hr_senior_09_004", 9, "query",
        "Перегрузка сотрудников проектами",
        "Сумма долей занятости больше 100%.",
        "<p><code>project_members.allocation</code> — доля занятости в проекте. Сумма активных "
        "участий больше 1 означает перегрузку, если проекты пересекаются по времени.</p>",
        "<p>Верните <code>employee_id</code>, <code>total_allocation</code>, <code>projects</code> "
        "для сотрудников с суммой активных долей больше 1. Сортируйте по "
        "<code>total_allocation</code> по убыванию, затем по <code>employee_id</code>.</p>",
        ["hr.project_members"],
        ["Фильтр left_on IS NULL.", "SUM(allocation), COUNT(*).",
         "HAVING sum(allocation) > 1."],
        """SELECT employee_id,
       sum(allocation) AS total_allocation,
       count(*) AS projects
FROM hr.project_members
WHERE left_on IS NULL
GROUP BY employee_id
HAVING sum(allocation) > 1
ORDER BY total_allocation DESC, employee_id""",
        "<p>Сумма долей — приближение: проекты могут не пересекаться по датам. "
        "Точная проверка требует интервалов проекта и даты.</p>",
        order=True,
        difficulty=2,
    ),
    manual_task(
        "hr_senior_09_005", 9, "design",
        "Историческая модель занятости",
        "SCD2 и защита от пересечений.",
        "<p>Историчность лучше хранить интервалами <code>[valid_from, valid_to)</code>. "
        "Пересечения запрещаются ограничением <code>EXCLUDE</code>, а не только процедурой загрузки.</p>",
        "<p>Спроектируйте <code>hr.employment_history</code> с защитой от пересечений и "
        "правилом закрытия предыдущей версии при переводе. Опишите миграцию.</p>",
        ["hr.employment_history"],
        ["Нужно расширение btree_gist для EXCLUDE по integer + диапазону.",
         "tstzrange/daterange с '[)'.",
         "Закрытие версии: valid_to = new.valid_from."],
        """CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE hr.employment_history
    ADD CONSTRAINT ex_employment_no_overlap
    EXCLUDE USING gist (
        employee_id WITH =,
        daterange(valid_from, valid_to, '[)') WITH &&
    );""",
        "<p><code>EXCLUDE</code> защищает инвариант при конкурентной записи. При переводе "
        "сначала закрывают текущую версию, затем вставляют новую — в одной транзакции, "
        "чтобы не оставить разрыв или пересечение.</p>",
        rubric=[
            "Использован интервал с полуоткрытой границей.",
            "Показано ограничение EXCLUDE.",
            "Описана транзакция перевода и миграция.",
        ],
        difficulty=3,
    ),
    manual_task(
        "fintech_senior_09_006", 9, "design",
        "Идемпотентный ETL через staging",
        "Загрузка платежей без дублей и с повторами.",
        "<p>ETL делится на extract, staging, validate и merge. Staging принимает сырые данные, "
        "проверки отбрасывают плохие строки, merge идемпотентен по ключу.</p>",
        "<p>Спроектируйте загрузку платежей в <code>fintech.transactions</code>: staging-таблица, "
        "ключ идемпотентности, валидации, повторный запуск, карантин ошибок.</p>",
        ["fintech.transactions", "fintech.ingestion_batches"],
        ["Staging без FK и тяжёлых CHECK.",
         "Уникальный ключ (source, external_id).",
         "ON CONFLICT DO NOTHING/UPDATE и RETURNING."],
        """CREATE TABLE fintech.transactions_staging (
    source         text NOT NULL,
    external_id    text NOT NULL,
    account_id     integer NOT NULL,
    amount         numeric(14, 2) NOT NULL,
    currency       char(3) NOT NULL,
    occurred_at    timestamptz NOT NULL,
    raw            jsonb NOT NULL,
    PRIMARY KEY (source, external_id)
);""",
        "<p>Staging принимает всё, включая плохие строки. Валидация переводит хорошие в "
        "целевую таблицу, плохие — в карантин с причиной. Повторный запуск не должен "
        "создавать дубли: ключ идемпотентности и <code>ON CONFLICT</code>.</p>",
        rubric=[
            "Есть staging и карантин ошибок.",
            "Ключ идемпотентности определён.",
            "Описаны повторный запуск и проверка.",
        ],
        difficulty=3,
    ),
    manual_task(
        "hr_senior_09_007", 9, "performance",
        "Триггер или ограничение",
        "Где заканчивается декларативность.",
        "<p>Ограничение проверяет инвариант и работает при конкурентной записи. Триггер "
        "может делать то же самое, но его легче случайно отключить и труднее тестировать.</p>",
        "<p>Для правила «зарплата сотрудника не выше максимума должности» выберите механизм, "
        "обоснуйте и покажите реализацию.</p>",
        ["hr.employees", "hr.positions", "hr.salary_history"],
        ["CHECK не может ссылаться на другую таблицу.",
         "Триггер BEFORE INSERT/UPDATE может проверить вилку.",
         "Альтернатива — функция и вызов из приложения."],
        """CREATE OR REPLACE FUNCTION hr.check_salary_range()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    max_amount numeric;
BEGIN
    SELECT p.max_salary INTO max_amount
    FROM hr.positions p
    JOIN hr.employees e ON e.position_id = p.id
    WHERE e.id = NEW.employee_id;
    IF NEW.amount > max_amount THEN
        RAISE EXCEPTION 'salary % above max %', NEW.amount, max_amount;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER trg_salary_range
BEFORE INSERT OR UPDATE ON hr.salary_history
FOR EACH ROW EXECUTE FUNCTION hr.check_salary_range();""",
        "<p><b>Выбор:</b> триггер, потому что правило межтабличное и CHECK его не выражает. "
        "<b>Цена:</b> дополнительное чтение на каждую запись и риск гонки при изменении вилки. "
        "<b>Проверка:</b> тест на границе и на конкурентном изменении.</p>",
        rubric=[
            "Объяснено, почему CHECK не подходит.",
            "Показан триггер или процедура.",
            "Учтена конкурентность и тест границы.",
        ],
        difficulty=3,
    ),
    manual_task(
        "fintech_senior_09_008", 9, "performance",
        "COPY против построчных INSERT",
        "Загрузка большого файла без раздувания WAL.",
        "<p><code>COPY</code> передаёт данные пакетно и обычно быстрее тысяч INSERT. "
        "Но он не валидирует бизнес-правила и требует доступного серверу файла или STDIN.</p>",
        "<p>Сравните протокол загрузки 1 млн строк через INSERT, <code>COPY</code> и "
        "<code>COPY</code> в staging + merge. Укажите метрики и риски.</p>",
        ["fintech.transactions", "fintech.ingestion_batches"],
        ["Измеряйте строки/сек и размер WAL.",
         "COPY в staging, затем validation + INSERT SELECT.",
         "Батчи и COMMIT влияют на WAL и блокировки."],
        """COPY fintech.transactions_staging
FROM STDIN WITH (FORMAT csv, HEADER true);

INSERT INTO fintech.transactions (...)
SELECT ...
FROM fintech.transactions_staging s
WHERE NOT EXISTS (
    SELECT 1 FROM fintech.transactions t
    WHERE t.idempotency_key = s.idempotency_key
);""",
        "<p><b>Ожидание:</b> COPY быстрее построчных INSERT, но без валидации. <b>Безопасный "
        "путь:</b> COPY в staging, проверки, затем merge. <b>Метрики:</b> строк/сек, WAL, "
        "latency коммита, блокировки. <b>Риск:</b> COPY не откатывает частично загруженный "
        "файл, если не обёрнут в транзакцию.</p>",
        rubric=[
            "Сравнены минимум два способа.",
            "Указаны метрики и риски.",
            "Предложен staging + merge.",
        ],
        difficulty=3,
    ),

    # Модуль 10
    sql_task(
        "ecommerce_senior_10_001", 10, "query",
        "Размеры когорт по месяцу первой покупки",
        "Определить первую квалифицирующую покупку.",
        "<p>Когорта — группа клиентов с общим месяцем первой покупки. "
        "Квалифицирующая покупка должна быть явно определена: здесь это <code>paid</code> "
        "или <code>delivered</code>.</p>",
        "<p>Верните <code>cohort</code> и <code>customers</code> — количество клиентов в каждой "
        "месячной когорте. Сортируйте по <code>cohort</code>.</p>",
        ["ecommerce.orders"],
        ["Сначала min(created_at) по customer_id с фильтром статусов.",
         "date_trunc('month', ...).", "GROUP BY cohort."],
        """WITH first_order AS (
    SELECT customer_id,
           date_trunc('month', min(created_at)) AS cohort
    FROM ecommerce.orders
    WHERE status IN ('paid', 'delivered')
    GROUP BY customer_id
)
SELECT cohort, count(*) AS customers
FROM first_order
GROUP BY cohort
ORDER BY cohort""",
        "<p>Если включить <code>pending</code>, когорта станет оптимистичной: клиент мог "
        "так и не оплатить. Определение должно быть частью метрики, а не комментарием.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "ecommerce_senior_10_002", 10, "query",
        "Retention первого месяца",
        "Доля клиентов, вернувшихся в следующий месяц.",
        "<p>Retention сравнивает активность с когортой. Нужно определить активность "
        "(оплаченный заказ), номер месяца от когорты и знаменатель — размер когорты.</p>",
        "<p>Верните <code>cohort</code>, <code>retained</code>, <code>cohort_size</code>, "
        "<code>retention_pct</code> для первого месяца после когорты. Сортируйте по <code>cohort</code>.</p>",
        ["ecommerce.orders"],
        ["Активность — DISTINCT customer_id + месяц.",
         "Номер месяца считайте по разнице year*12+month.",
         "COUNT(DISTINCT ...) FILTER (WHERE month_no = 1)."],
        """WITH first_order AS (
    SELECT customer_id, date_trunc('month', min(created_at)) AS cohort
    FROM ecommerce.orders
    WHERE status IN ('paid', 'delivered')
    GROUP BY customer_id
), activity AS (
    SELECT DISTINCT customer_id, date_trunc('month', created_at) AS month
    FROM ecommerce.orders
    WHERE status IN ('paid', 'delivered')
), cohort_activity AS (
    SELECT f.customer_id, f.cohort, a.month,
           ((extract(year FROM a.month) - extract(year FROM f.cohort)) * 12
            + extract(month FROM a.month) - extract(month FROM f.cohort))::int AS month_no
    FROM first_order f
    JOIN activity a ON a.customer_id = f.customer_id
)
SELECT cohort,
       count(DISTINCT customer_id) FILTER (WHERE month_no = 1) AS retained,
       count(DISTINCT customer_id) AS cohort_size,
       round(100.0 * count(DISTINCT customer_id) FILTER (WHERE month_no = 1)
             / count(DISTINCT customer_id), 1) AS retention_pct
FROM cohort_activity
GROUP BY cohort
ORDER BY cohort""",
        "<p>Когорта первого месяца включает саму покупку (<code>month_no = 0</code>). "
        "Если сравнивать с <code>month_no = 1</code>, это retention M1, а не M0.</p>",
        order=True,
        difficulty=4,
    ),
    sql_task(
        "ecommerce_senior_10_003", 10, "query",
        "Воронка по сессиям",
        "Сколько сессий дошло до каждого шага.",
        "<p>Воронка считается по уникальным сессиям на каждом шаге. "
        "<code>COUNT(DISTINCT session_id) FILTER (WHERE ...)</code> даёт несколько метрик "
        "за один проход без повторного чтения.</p>",
        "<p>Верните <code>stage</code> и <code>sessions</code> для шагов "
        "<code>view_product</code>, <code>add_to_cart</code>, <code>checkout</code>, "
        "<code>purchase</code>. Сортируйте по <code>stage</code>.</p>",
        ["ecommerce.customer_events"],
        ["UNION ALL четырёх агрегатов.", "COUNT(DISTINCT session_id).",
         "ORDER BY stage."],
        """SELECT stage, sessions
FROM (
    SELECT 'view_product' AS stage, count(DISTINCT session_id) AS sessions
    FROM ecommerce.customer_events WHERE event_type = 'view_product'
    UNION ALL
    SELECT 'add_to_cart', count(DISTINCT session_id)
    FROM ecommerce.customer_events WHERE event_type = 'add_to_cart'
    UNION ALL
    SELECT 'checkout', count(DISTINCT session_id)
    FROM ecommerce.customer_events WHERE event_type = 'checkout'
    UNION ALL
    SELECT 'purchase', count(DISTINCT session_id)
    FROM ecommerce.customer_events WHERE event_type = 'purchase'
) AS funnel
ORDER BY CASE stage
    WHEN 'view_product' THEN 1
    WHEN 'add_to_cart' THEN 2
    WHEN 'checkout' THEN 3
    WHEN 'purchase' THEN 4
END""",
        "<p>Это «сколько сессий имели событие», а не строгая последовательность. "
        "Строгая воронка проверяет порядок событий и обычно считается оконными функциями.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "ecommerce_senior_10_004", 10, "query",
        "RFM-сегментация клиентов",
        "Recency, Frequency, Monetary и пять бакетов.",
        "<p>RFM описывает клиента тремя метриками. <code>NTILE(5)</code> делит клиентов на "
        "пять групп по каждой метрике. Направление сортировки задаёт смысл оценки: "
        "свежие и частые получают больший балл.</p>",
        "<p>Верните <code>customer_id</code>, <code>recency_days</code>, <code>frequency</code>, "
        "<code>monetary</code>, <code>r_score</code>, <code>f_score</code>, <code>m_score</code> "
        "на контрольную дату <code>2025-12-31</code>. Сортируйте по <code>customer_id</code>.</p>",
        ["ecommerce.orders"],
        ["Recency = '2025-12-31' - max(created_at)::date.",
         "NTILE(5) OVER (ORDER BY recency_days DESC) для R.",
         "Для F и M — по возрастанию."],
        """WITH rfm AS (
    SELECT customer_id,
           (DATE '2025-12-31' - max(created_at)::date) AS recency_days,
           count(*) AS frequency,
           sum(total_amount) AS monetary
    FROM ecommerce.orders
    GROUP BY customer_id
), scored AS (
    SELECT *,
           ntile(5) OVER (ORDER BY recency_days DESC) AS r_score,
           ntile(5) OVER (ORDER BY frequency) AS f_score,
           ntile(5) OVER (ORDER BY monetary) AS m_score
    FROM rfm
)
SELECT customer_id, recency_days, frequency,
       round(monetary, 2) AS monetary,
       r_score, f_score, m_score
FROM scored
ORDER BY customer_id""",
        "<p>Контрольная дата фиксирована, иначе результат зависит от дня запуска. "
        "RFM без определения валюты, возвратов и отмен — только учебная сегментация.</p>",
        order=True,
        difficulty=4,
    ),
    manual_task(
        "ecommerce_senior_10_005", 10, "design",
        "Витрина когорт и retention",
        "Как хранить cohort-month и не пересчитывать всё.",
        "<p>Витрина когортного анализа — таблица <code>(cohort, month_no, customers)</code>. "
        "Она обновляется инкрементально и хранит определение метрики и версию данных.</p>",
        "<p>Спроектируйте витрину, расписание обновления и проверки. Опишите, как "
        "пересчитывать при поздних событиях.</p>",
        ["ecommerce.orders"],
        ["Ключ (cohort_month, month_no, metric_version).",
         "Инкрементальный merge по последним месяцам.",
         "Поздние события требуют пересчёта затронутых когорт."],
        """CREATE TABLE ecommerce.cohort_retention (
    cohort_month  date NOT NULL,
    month_no      integer NOT NULL CHECK (month_no >= 0),
    customers     integer NOT NULL,
    computed_at   timestamptz NOT NULL,
    PRIMARY KEY (cohort_month, month_no)
);""",
        "<p>Витрина хранит зерно «когорта × номер месяца». Определение активности и "
        "квалифицирующей покупки фиксируется в документации и версии. Поздние события "
        "ломают инкрементальность: пересчитывайте затронутые месяцы, а не всю историю.</p>",
        rubric=[
            "Определено зерно витрины.",
            "Есть инкрементальное обновление.",
            "Учтены поздние события и версия метрики.",
        ],
        difficulty=4,
    ),
    manual_task(
        "ecommerce_senior_10_006", 10, "design",
        "Модель данных для строгой воронки",
        "События, сессии и порядок шагов.",
        "<p>Строгая воронка требует последовательности: шаг засчитывается, только если "
        "предыдущий произошёл раньше в той же сессии. Это влияет на модель и индексы.</p>",
        "<p>Предложите таблицу событий и запрос строгой воронки. Объясните, как "
        "обрабатывать повторные и поздние события.</p>",
        ["ecommerce.customer_events"],
        ["Индекс (session_id, occurred_at, id).",
         "Оконные LAG/LEAD для проверки порядка.",
         "Позднее событие не должно переписывать историю."],
        """SELECT session_id,
       min(occurred_at) FILTER (WHERE event_type = 'view_product') AS viewed_at,
       min(occurred_at) FILTER (WHERE event_type = 'add_to_cart') AS carted_at,
       min(occurred_at) FILTER (WHERE event_type = 'purchase') AS purchased_at
FROM ecommerce.customer_events
GROUP BY session_id
HAVING min(occurred_at) FILTER (WHERE event_type = 'add_to_cart')
       > min(occurred_at) FILTER (WHERE event_type = 'view_product');""",
        "<p>Строгая воронка — это сравнение времён, а не просто наличие событий. "
        "Поздние события могут изменить результат, поэтому витрину нужно пересчитывать "
        "или фиксировать снимок.</p>",
        rubric=[
            "Определён порядок шагов.",
            "Показан запрос с проверкой времени.",
            "Описаны повторные и поздние события.",
        ],
        difficulty=4,
    ),
    manual_task(
        "ecommerce_senior_10_007", 10, "performance",
        "Окно и фрейм в retention",
        "Почему retention считается не тем окном.",
        "<p><code>COUNT(DISTINCT ...) OVER (PARTITION BY cohort)</code> может дать размер "
        "когорты, но не retention по месяцам. Фрейм и зерно должны соответствовать метрике.</p>",
        "<p>Объясните, почему оконный <code>COUNT</code> без группировки по месяцу неверен, "
        "и предложите корректный запрос.</p>",
        ["ecommerce.orders"],
        ["Сначала агрегация по когорте и месяцу.",
         "Затем оконная функция по когорте.",
         "Проверьте знаменатель."],
        """WITH cohort AS (
    SELECT customer_id, date_trunc('month', min(created_at)) AS cohort
    FROM ecommerce.orders GROUP BY customer_id
), activity AS (
    SELECT DISTINCT c.cohort, c.customer_id, date_trunc('month', o.created_at) AS month
    FROM cohort c JOIN ecommerce.orders o ON o.customer_id = c.customer_id
)
SELECT cohort, month, count(DISTINCT customer_id) AS active
FROM activity
GROUP BY cohort, month
ORDER BY cohort, month;""",
        "<p>Окно не заменяет группировку: сначала нужно получить активных по когорте и "
        "месяцу, затем считать долю от размера когорты. Иначе знаменатель относится не к тому "
        "зерну.</p>",
        rubric=[
            "Объяснено несоответствие зерна.",
            "Показана агрегация до окна.",
            "Проверен знаменатель retention.",
        ],
        difficulty=4,
    ),
    manual_task(
        "ecommerce_senior_10_008", 10, "performance",
        "Определение LTV",
        "Почему LTV без определения — бессмысленное число.",
        "<p>LTV может означать валовую выручку, выручку после возвратов или маржинальный доход. "
        "Разные определения дают разные числа и разные решения.</p>",
        "<p>Дайте три определения LTV для <code>ecommerce</code>, покажите SQL для каждого "
        "и объясните, когда какое использовать.</p>",
        ["ecommerce.orders", "ecommerce.payments", "ecommerce.refunds"],
        ["Валовая: сумма заказов.",
         "После возвратов: сумма successful payments минус refunds.",
         "Маржинальная: нужна себестоимость, которой в модели нет."],
        """-- Валовой LTV по клиенту
SELECT customer_id, round(sum(total_amount), 2) AS gross_ltv
FROM ecommerce.orders
WHERE status IN ('paid', 'delivered')
GROUP BY customer_id
ORDER BY customer_id;""",
        "<p><b>Валовой LTV</b> — сумма заказов. <b>Net LTV</b> — платежи минус возвраты. "
        "<b>Маржинальный LTV</b> требует себестоимости, которой в учебной схеме нет; "
        "подставлять выручку вместо маржи нельзя. <b>Выбор</b> зависит от решения: "
        "маркетинг, финансы или unit-экономика.</p>",
        rubric=[
            "Даны минимум два разных определения.",
            "Показан SQL и разница чисел.",
            "Указано, каких данных не хватает для маржи.",
        ],
        difficulty=4,
    ),

    # Модуль 11
    sql_task(
        "ecommerce_senior_11_001", 11, "query",
        "Выручка и заказы по клиентам",
        "Агрегация, которую optimизируют в этом модуле.",
        "<p>Запрос — база для упражнений по планам. Сначала получите корректный результат, "
        "затем снимайте baseline и сравнивайте планы.</p>",
        "<p>Верните <code>customer_id</code>, <code>orders</code>, <code>revenue</code> по "
        "клиентам с заказами. Сортируйте по <code>revenue</code> по убыванию, затем по "
        "<code>customer_id</code>.</p>",
        ["ecommerce.orders"],
        ["GROUP BY customer_id.", "COUNT(*), SUM(total_amount).", "ROUND до копеек."],
        """SELECT customer_id,
       count(*) AS orders,
       round(sum(total_amount), 2) AS revenue
FROM ecommerce.orders
GROUP BY customer_id
ORDER BY revenue DESC, customer_id""",
        "<p>На маленьких данных план может быть HashAggregate + Seq Scan. Для упражнения "
        "с индексом нужен объём; используйте схему <code>public</code> стенда индексов.</p>",
        order=True,
    ),
    sql_task(
        "ecommerce_senior_11_002", 11, "query",
        "Индексы без использований",
        "pg_stat_user_indexes.",
        "<p><code>idx_scan = 0</code> означает, что индекс ни разу не использовался с "
        "последнего сброса статистики. Это сигнал проверить, нужен ли он, а не приговор.</p>",
        "<p>Верните <code>schemaname</code>, <code>relname</code>, <code>indexrelname</code>, "
        "<code>idx_scan</code> для индексов схем <code>ecommerce</code> и <code>logistics</code> "
        "с нулевым числом сканирований. Сортируйте по <code>schemaname</code>, <code>relname</code>, "
        "<code>indexrelname</code>.</p>",
        ["pg_stat_user_indexes"],
        ["Фильтр по schemaname.", "idx_scan = 0.", "Сортировка по трём столбцам."],
        """SELECT schemaname, relname, indexrelname, idx_scan
FROM pg_stat_user_indexes
WHERE schemaname IN ('ecommerce', 'logistics')
  AND idx_scan = 0
ORDER BY schemaname, relname, indexrelname""",
        "<p>Статистика сбрасывается при перезапуске и <code>pg_stat_reset()</code>. "
        "Нулевой счётчик не доказывает ненужность: индекс мог ещё не встретить запрос.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "ecommerce_senior_11_003", 11, "query",
        "Полнотекстовый поиск по товарам",
        "to_tsvector и plainto_tsquery.",
        "<p><code>to_tsvector</code> приводит текст к лексемам, <code>plainto_tsquery</code> — "
        "поисковый запрос. Для русского нужна конфигурация <code>russian</code>.</p>",
        "<p>Верните <code>id</code>, <code>name</code> товаров, в названии которых встречается "
        "лексема «смартфон». Сортируйте по <code>id</code>.</p>",
        ["ecommerce.products"],
        ["to_tsvector('russian', name).", "@@ plainto_tsquery('russian', 'смартфон').",
         "Сортировка по id."],
        """SELECT id, name
FROM ecommerce.products
WHERE to_tsvector('russian', name) @@ plainto_tsquery('russian', 'смартфон')
ORDER BY id""",
        "<p>Без индекса запрос делает Seq Scan и считает tsvector на каждой строке. "
        "GIN-индекс по выражению ускоряет поиск, но занимает место и замедляет запись.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "logistics_senior_11_004", 11, "query",
        "Перевозки по месяцам и статусам",
        "Помесячная агрегация для отчёта.",
        "<p>Отчёт по перевозкам — типичный кандидат на партиционирование по дате. "
        "Сначала получите корректную агрегацию, затем обсуждайте pruning.</p>",
        "<p>Верните <code>month</code>, <code>status</code>, <code>shipments</code> за 2025 год. "
        "Сортируйте по <code>month</code>, <code>status</code>.</p>",
        ["logistics.shipments"],
        ["date_trunc('month', created_at).", "GROUP BY month, status.", "Сортировка."],
        """SELECT date_trunc('month', created_at) AS month,
       status,
       count(*) AS shipments
FROM logistics.shipments
WHERE created_at >= '2025-01-01'
  AND created_at <  '2026-01-01'
GROUP BY date_trunc('month', created_at), status
ORDER BY month, status""",
        "<p>Фильтр диапазоном по <code>created_at</code> сохраняет возможность pruning, "
        "если таблица будет партиционирована по этому столбцу.</p>",
        order=True,
    ),
    manual_task(
        "ecommerce_senior_11_005", 11, "design",
        "Индексы под список заказов",
        "Составной, частичный или covering.",
        "<p>Индекс проектируется под запрос: фильтры, сортировку, покрытие столбцов. "
        "Порядок ключей: сначала равенство, затем диапазон/сортировка.</p>",
        "<p>Для запроса «последние 20 оплаченных заказов клиента» предложите индекс и "
        "обоснуйте порядок колонок. Сравните с covering-вариантом.</p>",
        ["ecommerce.orders"],
        ["WHERE customer_id = ? AND status = 'paid'.",
         "ORDER BY created_at DESC, id DESC.",
         "INCLUDE (total_amount) для Index Only Scan."],
        """CREATE INDEX ix_orders_customer_status_created
    ON ecommerce.orders (customer_id, status, created_at DESC, id DESC)
    INCLUDE (total_amount);""",
        "<p>Ключевые колонки обслуживают фильтр и сортировку, <code>INCLUDE</code> добавляет "
        "поле отчёта. Covering-индекс ускоряет чтение, но увеличивает размер и цену записи.</p>",
        rubric=[
            "Порядок ключей соответствует равенству и сортировке.",
            "Объяснён INCLUDE.",
            "Учтена цена записи.",
        ],
        difficulty=3,
    ),
    manual_task(
        "logistics_senior_11_006", 11, "design",
        "Партиционирование событий",
        "Range по месяцу и pruning.",
        "<p>События растут быстро и обычно фильтруются по времени. Range-партиции по месяцу "
        "дают pruning и упрощают архивирование. Слишком мелкие партиции увеличивают каталог.</p>",
        "<p>Спроектируйте партиционирование <code>logistics.shipment_events</code> по "
        "<code>event_time</code>. Покажите DDL, запрос с pruning и план миграции.</p>",
        ["logistics.shipment_events"],
        ["PARTITION BY RANGE (event_time).",
         "Фильтр диапазоном, не функцией над колонкой.",
         "Секундарные индексы создаются на партициях."],
        """CREATE TABLE logistics.shipment_events_part (
    id bigint NOT NULL,
    shipment_id integer NOT NULL,
    event_type text NOT NULL,
    event_time timestamptz NOT NULL,
    ingestion_time timestamptz NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb
) PARTITION BY RANGE (event_time);

CREATE TABLE logistics.shipment_events_2025_01
    PARTITION OF logistics.shipment_events_part
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');""",
        "<p><b>Pruning</b> работает при фильтре по <code>event_time</code> диапазоном. "
        "<b>Миграция:</b> создать партиционированную таблицу, перенести данные батчами, "
        "переключить имя, проверить планы и откат.</p>",
        rubric=[
            "Ключ партиции соответствует фильтрам.",
            "Показан DDL и pruning.",
            "Есть план миграции и отката.",
        ],
        difficulty=4,
    ),
    manual_task(
        "ecommerce_senior_11_007", 11, "performance",
        "Expression index",
        "Функция над колонкой убивает обычный индекс.",
        "<p>Индекс по <code>created_at</code> не используется, если предикат — "
        "<code>date_trunc('day', created_at) = ...</code>. Нужен индекс по выражению "
        "или переписанный предикат.</p>",
        "<p>Дано: <code>WHERE date_trunc('day', created_at) = '2025-06-01'</code>. "
        "Предложите два решения и сравните цену.</p>",
        ["ecommerce.orders"],
        ["Переписать в диапазон [day, day+1).",
         "Или CREATE INDEX ... (date_trunc('day', created_at)).",
         "Проверить EXPLAIN до/после."],
        """-- Решение 1: sargable-предикат
WHERE created_at >= '2025-06-01'
  AND created_at <  '2025-06-02';

-- Решение 2: индекс по выражению
CREATE INDEX ix_orders_day ON ecommerce.orders ((date_trunc('day', created_at)));""",
        "<p><b>Предпочтительно</b> переписать предикат: он использует обычный индекс и "
        "понятен планировщику. <b>Expression index</b> нужен, если переписать нельзя. "
        "<b>Цена:</b> дополнительный индекс на запись и место.</p>",
        rubric=[
            "Предложены оба решения.",
            "Показан EXPLAIN до/после.",
            "Сравнена цена индекса.",
        ],
        difficulty=3,
    ),
    manual_task(
        "logistics_senior_11_008", 11, "performance",
        "Устаревшая статистика",
        "Оценка строк расходится с фактом.",
        "<p>Планировщик оценивает кардинальность по статистике. После массовой загрузки "
        "или неравномерного распределения оценка может ошибаться в разы.</p>",
        "<p>Как обнаружить проблему в <code>EXPLAIN ANALYZE</code>, какие запросы к "
        "<code>pg_stats</code> использовать и когда помогает <code>ANALYZE</code>, а когда — "
        "изменение модели/запроса?</p>",
        ["logistics.shipments", "logistics.shipment_events"],
        ["Сравните estimated rows и actual rows.",
         "pg_stats: n_distinct, histogram_bounds, correlation.",
         "ANALYZE обновляет статистику; extended statistics — для корреляций."],
        """EXPLAIN (ANALYZE, BUFFERS)
SELECT * FROM logistics.shipment_events
WHERE shipment_id = 42 AND event_type = 'delivered';

ANALYZE logistics.shipment_events;""",
        "<p><b>Диагностика:</b> actual rows отличаются от estimated в десятки раз. "
        "<b>Причина:</b> устаревшая статистика, коррелированные столбцы, функции в предикате. "
        "<b>Лечение:</b> ANALYZE, extended statistics, переписывание предиката. "
        "<b>Не лечение:</b> слепое изменение planner cost.</p>",
        rubric=[
            "Показано сравнение estimated/actual.",
            "Использованы pg_stats или extended statistics.",
            "Разделены статистика и переписывание запроса.",
        ],
        difficulty=4,
    ),

    # Модуль 12
    sql_task(
        "fintech_senior_12_001", 12, "query",
        "Ожидающие блокировки",
        "pg_locks и pg_stat_activity.",
        "<p><code>pg_locks.granted = false</code> показывает ожидания. Соединение с "
        "<code>pg_stat_activity</code> даёт запрос и состояние процесса.</p>",
        "<p>Верните <code>pid</code>, <code>state</code>, <code>locktype</code>, "
        "<code>relation</code>, <code>mode</code>, <code>granted</code> для невыданных блокировок. "
        "Сортируйте по <code>pid</code>.</p>",
        ["pg_locks", "pg_stat_activity"],
        ["JOIN по pid.", "WHERE NOT granted.", "relation::text."],
        """SELECT a.pid,
       a.state,
       l.locktype,
       l.relation::text AS relation,
       l.mode,
       l.granted
FROM pg_locks l
JOIN pg_stat_activity a ON a.pid = l.pid
WHERE NOT l.granted
ORDER BY a.pid""",
        "<p>В спокойной базе результат пуст. Для упражнения откройте две сессии и "
        "захватите строку в одной, затем попробуйте обновить её в другой.</p>",
        order=True,
        difficulty=3,
    ),
    sql_task(
        "fintech_senior_12_002", 12, "query",
        "Очередь pending-операций",
        "Стабильный порядок для воркера.",
        "<p>Очередь должна иметь стабильный порядок и ограничение. В реальном воркере "
        "к этому запросу добавляют <code>FOR UPDATE SKIP LOCKED</code>.</p>",
        "<p>Верните <code>id</code>, <code>status</code>, <code>occurred_at</code> первых "
        "10 операций в статусе <code>pending</code>. Сортируйте по <code>occurred_at</code>, "
        "затем по <code>id</code>.</p>",
        ["fintech.transactions"],
        ["WHERE status = 'pending'.", "ORDER BY occurred_at, id.", "LIMIT 10."],
        """SELECT id, status, occurred_at
FROM fintech.transactions
WHERE status = 'pending'
ORDER BY occurred_at, id
LIMIT 10""",
        "<p>Без <code>FOR UPDATE</code> два воркера могут взять одну строку. "
        "<code>SKIP LOCKED</code> позволяет им не ждать друг друга.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "fintech_senior_12_003", 12, "query",
        "Права ролей на таблицы",
        "information_schema.role_table_grants.",
        "<p>Права выдаются ролям, а не пользователям напрямую. "
        "<code>role_table_grants</code> показывает эффективные гранты для текущего пользователя.</p>",
        "<p>Верните <code>grantee</code>, <code>table_schema</code>, <code>table_name</code>, "
        "<code>privilege_type</code> для схем <code>ecommerce</code> и <code>fintech</code>. "
        "Сортируйте по <code>grantee</code>, <code>table_schema</code>, <code>table_name</code>, "
        "<code>privilege_type</code>.</p>",
        ["information_schema.role_table_grants"],
        ["Фильтр по table_schema.", "Сортировка по четырём столбцам."],
        """SELECT grantee, table_schema, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE table_schema IN ('ecommerce', 'fintech')
ORDER BY grantee, table_schema, table_name, privilege_type""",
        "<p>Владелец таблицы имеет все права и может не отображаться как отдельный грант. "
        "Проверяйте права под целевой ролью, а не только под администратором.</p>",
        order=True,
        difficulty=2,
    ),
    sql_task(
        "hr_senior_12_004", 12, "query",
        "Политики RLS",
        "pg_policies.",
        "<p>RLS включается на таблице, политики задают предикат. "
        "<code>pg_policies</code> показывает команду, роли и выражение.</p>",
        "<p>Верните <code>schemaname</code>, <code>tablename</code>, <code>policyname</code>, "
        "<code>permissive</code>, <code>roles</code>, <code>cmd</code>, <code>qual</code> "
        "для всех политик. Сортируйте по <code>schemaname</code>, <code>tablename</code>, "
        "<code>policyname</code>.</p>",
        ["pg_policies"],
        ["SELECT из pg_policies.", "Сортировка по трём столбцам."],
        """SELECT schemaname, tablename, policyname,
       permissive, roles, cmd, qual
FROM pg_policies
ORDER BY schemaname, tablename, policyname""",
        "<p>В учебной базе политик может не быть — это нормально. Задание проверяет умение "
        "читать каталог, а не наличие конкретной политики.</p>",
        order=True,
        difficulty=2,
    ),
    manual_task(
        "fintech_senior_12_005", 12, "design",
        "Таблица очереди задач",
        "Статусы, захват, повтор и dead letter.",
        "<p>Очередь в PostgreSQL — это таблица с статусами и блокировкой строк. "
        "Важно, чтобы захват был атомарным, а повтор не терял задачу.</p>",
        "<p>Спроектируйте очередь для <code>fintech.transactions</code>: поля, индексы, "
        "запрос захвата, обработка ошибок и dead letter.</p>",
        ["fintech.transactions"],
        ["Статусы: pending, processing, done, failed.",
         "Индекс (status, occurred_at, id).",
         "FOR UPDATE SKIP LOCKED + UPDATE ... RETURNING."],
        """CREATE TABLE fintech.jobs (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payload      jsonb NOT NULL,
    status       text NOT NULL DEFAULT 'pending'
                 CHECK (status IN ('pending', 'processing', 'done', 'failed')),
    attempts     integer NOT NULL DEFAULT 0,
    available_at timestamptz NOT NULL DEFAULT now(),
    locked_by    text,
    locked_at    timestamptz
);
CREATE INDEX ix_jobs_claim ON fintech.jobs (status, available_at, id);""",
        "<p>Захват: <code>UPDATE ... SET status='processing' ... WHERE id IN (SELECT ... FOR UPDATE SKIP LOCKED) RETURNING *</code>. "
        "Повтор — по <code>attempts</code> и <code>available_at</code>. Dead letter — "
        "отдельный статус или таблица после N попыток.</p>",
        rubric=[
            "Есть атомарный захват.",
            "Учтены повтор и dead letter.",
            "Индекс поддерживает выборку очереди.",
        ],
        difficulty=4,
    ),
    manual_task(
        "hr_senior_12_006", 12, "design",
        "RLS для HR-данных",
        "Сотрудник видит только свои записи.",
        "<p>RLS задаёт предикат на строки. Для HR нужно, чтобы обычный сотрудник видел "
        "свои данные, а HR — все. Политика не должна зависеть от search_path.</p>",
        "<p>Предложите роли, политики и способ передать идентификатор текущего сотрудника.</p>",
        ["hr.employees", "hr.salaries"],
        ["ALTER TABLE ... ENABLE ROW LEVEL SECURITY.",
         "current_setting('app.employee_id')::int.",
         "Отдельная политика для hr_role."],
        """ALTER TABLE hr.salaries ENABLE ROW LEVEL SECURITY;

CREATE POLICY salaries_self ON hr.salaries
    FOR SELECT
    USING (employee_id = current_setting('app.employee_id')::int);

CREATE POLICY salaries_hr ON hr.salaries
    FOR ALL
    TO hr_role
    USING (true);""",
        "<p>Политики комбинируются по <code>OR</code> для permissive. Владелец таблицы "
        "обходит RLS, если не включён <code>FORCE ROW LEVEL SECURITY</code>. "
        "Проверяйте под отдельной ролью и с явным <code>app.employee_id</code>.</p>",
        rubric=[
            "Политика для сотрудника и для HR.",
            "Идентификатор передаётся явно.",
            "Учтён обход RLS владельцем.",
        ],
        difficulty=4,
    ),
    manual_task(
        "fintech_senior_12_007", 12, "performance",
        "Порядок захвата и дедлок",
        "Как две транзакции блокируют друг друга.",
        "<p>Дедлок возникает при разном порядке захвата ресурсов. Решение — единый порядок "
        "и короткие транзакции. PostgreSQL обнаруживает дедлок и завершает одну транзакцию.</p>",
        "<p>Опишите сценарий дедлока на <code>fintech.accounts</code> и покажите, как "
        "переписать операции, чтобы его не было.</p>",
        ["fintech.accounts", "fintech.ledger_entries"],
        ["Транзакция A: account 1, затем 2. B: 2, затем 1.",
         "Сортируйте id перед захватом.",
         "Проверьте pg_locks и wait_event."],
        """BEGIN;
SELECT id FROM fintech.accounts
WHERE id IN (1, 2)
ORDER BY id
FOR UPDATE;
-- затем изменения в том же порядке
COMMIT;""",
        "<p><b>Сценарий:</b> A держит 1 и ждёт 2, B держит 2 и ждёт 1. <b>Исправление:</b> "
        "захватывать счета в одном порядке (по id). <b>Проверка:</b> две сессии, "
        "<code>pg_locks</code>, <code>wait_event_type='Lock'</code>.</p>",
        rubric=[
            "Описан сценарий с двумя сессиями.",
            "Предложен единый порядок захвата.",
            "Показана диагностика.",
        ],
        difficulty=4,
    ),
    manual_task(
        "fintech_senior_12_008", 12, "performance",
        "SKIP LOCKED под нагрузкой",
        "Очередь без ожиданий и без потерь.",
        "<p><code>FOR UPDATE SKIP LOCKED</code> позволяет воркерам не ждать занятые строки. "
        "Но он не гарантирует порядок и требует обработки «пустой очереди».</p>",
        "<p>Сравните <code>FOR UPDATE</code>, <code>NOWAIT</code> и <code>SKIP LOCKED</code> "
        "для очереди. Предложите протокол измерения при 10 воркерах.</p>",
        ["fintech.transactions"],
        ["SKIP LOCKED пропускает занятые строки.",
         "NOWAIT сразу даёт ошибку.",
         "Измеряйте throughput, ошибки и задержку."],
        """BEGIN;
WITH claimed AS (
    SELECT id FROM fintech.transactions
    WHERE status = 'pending'
    ORDER BY occurred_at, id
    FOR UPDATE SKIP LOCKED
    LIMIT 10
)
UPDATE fintech.transactions t
SET status = 'processing'
FROM claimed c
WHERE t.id = c.id
RETURNING t.id;
COMMIT;""",
        "<p><b>SKIP LOCKED</b> — для конкурирующих воркеров. <b>NOWAIT</b> — когда лучше "
        "ошибка, чем ожидание. <b>Протокол:</b> 10 воркеров, фиксированная очередь, "
        "измерять throughput, число пустых захватов, ошибки и p95 задержки.</p>",
        rubric=[
            "Сравнены три режима блокировки.",
            "Показан атомарный захват.",
            "Есть протокол измерения.",
        ],
        difficulty=4,
    ),
]
