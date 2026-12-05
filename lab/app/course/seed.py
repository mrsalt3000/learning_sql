"""Детерминированные учебные данные для четырёх схем курса.

Профиль Small: тысячи строк, а не миллионы. Тяжёлые объёмы для
производительных глав остаются в существующей схеме public (стенд индексов).
"""

from __future__ import annotations

import json
import math
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from psycopg.types.json import Jsonb
from sqlalchemy import text

RNG = random.Random(4242)
UTC = timezone.utc

FIRST = [
    "Анна", "Борис", "Вера", "Глеб", "Дарья", "Егор", "Жанна", "Иван",
    "Ксения", "Лев", "Мария", "Никита", "Ольга", "Павел", "Рита", "Семён",
    "Татьяна", "Ульяна", "Фёдор", "Элина",
]
LAST = [
    "Иванов", "Петров", "Смирнов", "Кузнецов", "Соколов", "Попов", "Лебедев",
    "Козлов", "Новиков", "Морозов", "Волков", "Зайцев", "Павлов", "Семёнов",
    "Голубев", "Виноградов", "Богданов", "Воробьёв", "Фёдоров", "Михайлов",
]
CITIES = ["Москва", "Казань", "Новосибирск", "Екатеринбург", "Самара", "Тбилиси", "Алматы", "Минск"]
COUNTRIES = ["RU", "KZ", "BY", "DE", "US", "AM"]


def money(value: float | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


def dt(year: int, month: int, day: int, hour: int = 12) -> datetime:
    return datetime(year, month, day, hour, tzinfo=UTC)


def insert(cur, table: str, columns: list[str], rows: list[tuple]) -> None:
    if not rows:
        return
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})"
    cur.executemany(sql, rows)


def seed_ecommerce(cur) -> None:
    customers = []
    for i in range(1, 41):
        name = f"{FIRST[(i - 1) % len(FIRST)]} {LAST[(i * 3) % len(LAST)]}"
        last_ip = None if i in (3, 17, 29) else f"10.0.0.{i}"
        customers.append((
            i, f"user{i:02d}@example.com", name, COUNTRIES[i % len(COUNTRIES)],
            i % 7 != 0, dt(2024, 1, 5) + timedelta(days=11 * (i - 1)), last_ip,
        ))
    insert(cur, "ecommerce.customers",
           ["id", "email", "full_name", "country", "is_active", "created_at", "last_ip"], customers)

    addresses = []
    addr_id = 1
    for i in range(1, 36):
        addresses.append((addr_id, i, "shipping", CITIES[i % len(CITIES)],
                          COUNTRIES[i % len(COUNTRIES)], True))
        addr_id += 1
        if i <= 10:
            addresses.append((addr_id, i, "billing", CITIES[(i + 2) % len(CITIES)],
                              COUNTRIES[i % len(COUNTRIES)], False))
            addr_id += 1
    insert(cur, "ecommerce.addresses",
           ["id", "customer_id", "kind", "city", "country", "is_default"], addresses)

    categories = [
        (1, "Электроника", None), (2, "Смартфоны", 1), (3, "Ноутбуки", 1),
        (4, "Аудио", 1), (5, "Дом", None), (6, "Бытовая техника", 5),
        (7, "Мебель", 5), (8, "Аксессуары", None), (9, "Чехлы", 8),
        (10, "Зарядки", 8),
    ]
    insert(cur, "ecommerce.categories", ["id", "name", "parent_id"], categories)

    products = []
    product_prices: dict[int, Decimal] = {}
    for i in range(1, 61):
        price = money(500 + (i * 137) % 9500)
        product_prices[i] = price
        attrs = {
            "brand": ["North", "Orbit", "Lumen", "Delta"][i % 4],
            "color": ["black", "white", "blue", "red"][i % 4],
            "weight_g": 100 + i * 13,
            "warranty_months": 12 if i % 3 else 24,
        }
        tags = [tag for tag in ("new", "sale", "eco", "premium") if (i + len(tag)) % 3 == 0]
        products.append((
            i, f"Товар {i:02d} · {categories[i % 10][1]}", price,
            i % 13 != 0, dt(2023, 6, 1) + timedelta(days=7 * i),
            Jsonb(attrs), tags,
        ))
    insert(cur, "ecommerce.products",
           ["id", "name", "unit_price", "is_active", "created_at", "attributes", "tags"], products)

    product_categories = []
    seen_product_categories: set[tuple[int, int]] = set()
    for i in range(1, 61):
        primary = i % 10 + 1
        product_categories.append((i, primary, True))
        seen_product_categories.add((i, primary))
    for i in range(1, 11):
        if (i, 8) not in seen_product_categories:
            product_categories.append((i, 8, False))
            seen_product_categories.add((i, 8))
    for i in range(11, 16):
        if (i, 9) not in seen_product_categories:
            product_categories.append((i, 9, False))
            seen_product_categories.add((i, 9))
    insert(cur, "ecommerce.product_categories",
           ["product_id", "category_id", "is_primary"], product_categories)

    inventory = []
    for i in range(1, 61):
        quantity = (i * 37) % 201
        reserved = quantity // 5 if i % 4 == 0 else 0
        inventory.append((i, quantity, reserved, dt(2025, 12, 1, 8) + timedelta(hours=i)))
    insert(cur, "ecommerce.inventory",
           ["product_id", "quantity", "reserved", "updated_at"], inventory)

    coupons = [
        (1, "SALE10", money(10), date(2024, 1, 1), date(2025, 12, 31), 1000, True),
        (2, "SALE15", money(15), date(2024, 6, 1), date(2025, 12, 31), 500, True),
        (3, "WELCOME5", money(5), date(2024, 1, 1), date(2025, 12, 31), 5000, True),
        (4, "SUMMER20", money(20), date(2024, 6, 1), date(2024, 8, 31), 300, False),
        (5, "BLACK25", money(25), date(2024, 11, 20), date(2024, 11, 30), 200, False),
    ]
    insert(cur, "ecommerce.coupons",
           ["id", "code", "discount_pct", "valid_from", "valid_to", "max_uses", "is_active"], coupons)

    statuses = (
        ["delivered"] * 10 + ["paid"] * 3 + ["shipped"] * 2
        + ["pending"] * 2 + ["cancelled"] * 2 + ["refunded"]
    )
    orders = []
    order_items = []
    item_id = 1
    order_meta: dict[int, dict] = {}
    for i in range(1, 201):
        customer_id = 1 + (i * 7) % 38
        created = dt(2024, 1, 1, 9) + timedelta(days=(i * 13) % 700, hours=i % 10)
        status = statuses[(i - 1) % len(statuses)]
        total = Decimal("0.00")
        for j in range(1 + i % 4):
            product_id = 1 + (i * 5 + j * 11) % 58
            quantity = 1 + (i + j) % 3
            factor = Decimal("0.85") + Decimal((i + j) % 7) * Decimal("0.05")
            unit_price = money(product_prices[product_id] * factor)
            total += unit_price * quantity
            order_items.append((item_id, i, product_id, quantity, unit_price))
            item_id += 1
        total = money(total)
        paid_at = shipped_at = delivered_at = cancelled_at = None
        if status not in ("pending", "cancelled"):
            paid_at = created + timedelta(hours=3)
        if status in ("shipped", "delivered", "refunded"):
            shipped_at = created + timedelta(days=2)
        if status in ("delivered", "refunded"):
            delivered_at = created + timedelta(days=5)
        if status == "cancelled":
            cancelled_at = created + timedelta(days=1)
        coupon_id = i % 9 + 1 if i % 9 < 5 else None
        orders.append((i, customer_id, status, created, paid_at, shipped_at,
                       delivered_at, cancelled_at, total, coupon_id))
        order_meta[i] = {"created": created, "status": status, "paid_at": paid_at,
                         "shipped_at": shipped_at, "delivered_at": delivered_at,
                         "cancelled_at": cancelled_at, "total": total}

    insert(cur, "ecommerce.orders",
           ["id", "customer_id", "status", "created_at", "paid_at", "shipped_at",
            "delivered_at", "cancelled_at", "total_amount", "coupon_id"], orders)
    insert(cur, "ecommerce.order_items",
           ["id", "order_id", "product_id", "quantity", "unit_price"], order_items)

    payments = []
    payment_id = 1
    paid_order_payment: dict[int, tuple[int, Decimal]] = {}
    for order_id, meta in order_meta.items():
        if meta["status"] in ("pending", "cancelled"):
            continue
        if order_id % 13 == 0:
            payments.append((payment_id, order_id, money(meta["total"] * Decimal("0.5")),
                             "card", "failed", meta["created"] + timedelta(minutes=10),
                             f"pay-{payment_id:05d}"))
            payment_id += 1
        method = ["card", "wallet", "transfer", "cash"][order_id % 4]
        payments.append((payment_id, order_id, meta["total"], method, "succeeded",
                         meta["paid_at"], f"pay-{payment_id:05d}"))
        paid_order_payment[order_id] = (payment_id, meta["total"])
        payment_id += 1
    insert(cur, "ecommerce.payments",
           ["id", "order_id", "amount", "method", "status", "paid_at", "external_ref"], payments)

    # Две намеренные расхождения для задач «найдите ошибку в данных».
    cur.execute("UPDATE ecommerce.orders SET total_amount = total_amount + 100 WHERE id = 77")
    cur.execute(
        "UPDATE ecommerce.payments SET amount = amount + 50 "
        "WHERE id = (SELECT min(id) FROM ecommerce.payments "
        "            WHERE order_id = 88 AND status = 'succeeded')"
    )

    refunds = []
    refund_id = 1
    for order_id, (pay_id, total) in paid_order_payment.items():
        meta = order_meta[order_id]
        if meta["status"] == "refunded" or order_id % 19 == 0:
            amount = money(total * Decimal("0.4"))
            refunds.append((refund_id, pay_id, amount, "частичный возврат",
                            meta["created"] + timedelta(days=7)))
            refund_id += 1
    insert(cur, "ecommerce.refunds",
           ["id", "payment_id", "amount", "reason", "created_at"], refunds)

    reviews = []
    seen: set[tuple[int, int]] = set()
    review_id = 1
    for i in range(1, 120):
        pair = (1 + (i * 3) % 50, 1 + (i * 7) % 38)
        if pair in seen:
            continue
        seen.add(pair)
        reviews.append((review_id, pair[0], pair[1], 1 + i % 5,
                        None if i % 4 == 0 else f"Отзыв №{i}: {['плохо', 'нормально', 'хорошо', 'отлично'][i % 4]}",
                        dt(2024, 2, 1) + timedelta(days=i * 5)))
        review_id += 1
        if len(reviews) == 80:
            break
    insert(cur, "ecommerce.reviews",
           ["id", "product_id", "customer_id", "rating", "comment", "created_at"], reviews)

    history = []
    history_id = 1
    for order_id, meta in order_meta.items():
        events = [("pending", meta["created"])]
        if meta["paid_at"]:
            events.append(("paid", meta["paid_at"]))
        if meta["shipped_at"]:
            events.append(("shipped", meta["shipped_at"]))
        if meta["delivered_at"]:
            events.append(("delivered", meta["delivered_at"]))
        if meta["cancelled_at"]:
            events.append(("cancelled", meta["cancelled_at"]))
        if meta["status"] == "refunded":
            events.append(("refunded", meta["created"] + timedelta(days=7)))
        for status, changed_at in events:
            history.append((history_id, order_id, status, changed_at))
            history_id += 1
    insert(cur, "ecommerce.order_status_history",
           ["id", "order_id", "status", "changed_at"], history)

    carts = []
    for i in range(1, 61):
        customer_id = 1 + (i % 38)
        created = dt(2025, 1, 1, 8) + timedelta(days=i * 5)
        converted = i if i <= 40 else None
        carts.append((i, customer_id, created, converted))
    insert(cur, "ecommerce.carts",
           ["id", "customer_id", "created_at", "converted_order_id"], carts)

    cart_items = []
    for i in range(1, 151):
        cart_id = 1 + (i % 60)
        cart_items.append((i, cart_id, 1 + (i * 3) % 60, 1 + i % 3,
                           dt(2025, 1, 1, 9) + timedelta(hours=i * 7)))
    insert(cur, "ecommerce.cart_items",
           ["id", "cart_id", "product_id", "quantity", "added_at"], cart_items)

    events = []
    event_id = 1
    for session_no in range(1, 101):
        session_id = uuid.UUID(int=(0xC0FFEE << 96) + session_no)
        customer_id = 1 + (session_no * 7) % 40
        session_events = ["view_product"]
        if session_no % 10 != 0:
            session_events.append("add_to_cart")
        if session_no % 10 not in (0, 1):
            session_events.append("checkout")
        if session_no % 10 not in (0, 1, 2):
            session_events.append("purchase")
        if session_no <= 60:
            session_events.append("search")
        for seq, event_type in enumerate(session_events):
            props = {"source": ["web", "mobile", "email"][session_no % 3]}
            if event_type in ("view_product", "add_to_cart"):
                props["product_id"] = 1 + (session_no * 3 + seq) % 60
            if event_type == "purchase":
                props["amount"] = float(money(500 + session_no * 7))
            events.append((
                event_id, customer_id, session_id, event_type,
                dt(2025, 1, 1, 8) + timedelta(hours=session_no * 6 + seq),
                Jsonb(props),
            ))
            event_id += 1
    insert(cur, "ecommerce.customer_events",
           ["id", "customer_id", "session_id", "event_type", "occurred_at", "properties"], events)


def seed_hr(cur) -> None:
    departments = [
        (1, "Executive", None, date(2015, 1, 1)),
        (2, "Engineering", 1, date(2015, 1, 1)),
        (3, "Data", 2, date(2016, 3, 1)),
        (4, "Sales", 1, date(2015, 1, 1)),
        (5, "Marketing", 1, date(2015, 6, 1)),
        (6, "HR", 1, date(2015, 1, 1)),
        (7, "Finance", 1, date(2015, 1, 1)),
        (8, "Support", 2, date(2017, 9, 1)),
    ]
    insert(cur, "hr.departments", ["id", "name", "parent_id", "created_at"], departments)

    positions = [
        (1, "CEO", "E", money(400000), money(700000)),
        (2, "Engineering Manager", "S", money(250000), money(400000)),
        (3, "Data Engineer", "M", money(150000), money(260000)),
        (4, "Analyst", "M", money(120000), money(220000)),
        (5, "Sales Manager", "S", money(180000), money(300000)),
        (6, "Sales Representative", "J", money(70000), money(140000)),
        (7, "Marketing Manager", "S", money(170000), money(280000)),
        (8, "HR Manager", "S", money(160000), money(260000)),
        (9, "Marketing Specialist", "J", money(65000), money(130000)),
        (10, "Accountant", "M", money(90000), money(170000)),
        (11, "Support Specialist", "J", money(60000), money(120000)),
        (12, "HR Specialist", "J", money(60000), money(120000)),
    ]
    insert(cur, "hr.positions",
           ["id", "title", "grade", "min_salary", "max_salary"], positions)

    employees = []
    employee_position: dict[int, int] = {}
    for i in range(1, 41):
        if i == 1:
            dept, pos, manager = 1, 1, None
            hired = date(2015, 1, 1)
        elif i <= 8:
            dept = i
            pos = {2: 2, 3: 2, 4: 5, 5: 7, 6: 8, 7: 10, 8: 2}[i]
            manager = 1
            hired = date(2015 + i % 3, 1 + i % 12, 1)
        elif i == 40:
            dept, pos, manager = 3, 4, None
            hired = date(2024, 2, 1)
        else:
            dept = 2 + (i % 7)
            pos = {2: 3, 3: 4, 4: 6, 5: 9, 6: 12, 7: 10, 8: 11}[dept]
            manager = {2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8}[dept]
            hired = date(2016 + i % 9, 1 + (i * 3) % 12, 1 + i % 27)
        terminated = date(2025, 6, 30) if i in (35, 36, 37, 38) else None
        employees.append((
            i, f"{FIRST[(i * 5) % 20]} {LAST[(i * 7) % 20]}",
            f"emp{i:03d}@example.com", dept, pos, manager, hired, terminated,
            date(1982 + i % 18, 1 + i % 12, 1 + i % 27), COUNTRIES[i % 3],
        ))
        employee_position[i] = pos
    insert(cur, "hr.employees",
           ["id", "full_name", "email", "department_id", "position_id", "manager_id",
            "hired_at", "terminated_at", "birth_date", "country"], employees)

    employment = []
    emp_hist_id = 1
    for i in range(1, 41):
        emp = next(row for row in employees if row[0] == i)
        dept, pos, hired, terminated = emp[3], emp[4], emp[6], emp[7]
        if i in (10, 20, 30):
            promoted = date(hired.year + 2, hired.month, hired.day)
            old_pos = 3 if pos == 4 else (4 if pos == 3 else pos)
            employment.append((emp_hist_id, i, dept, old_pos, hired, promoted, Decimal("1.00")))
            emp_hist_id += 1
            employment.append((emp_hist_id, i, dept, pos, promoted, terminated, Decimal("1.00")))
        else:
            employment.append((emp_hist_id, i, dept, pos, hired, terminated, Decimal("1.00")))
        emp_hist_id += 1
    insert(cur, "hr.employment_history",
           ["id", "employee_id", "department_id", "position_id",
            "valid_from", "valid_to", "fte"], employment)

    salary_history = []
    salary_id = 1
    for emp in employees:
        i, pos, hired, terminated = emp[0], emp[4], emp[6], emp[7]
        base = money(positions[pos - 1][3] + (positions[pos - 1][4] - positions[pos - 1][3]) * Decimal("0.4"))
        if i in (10, 20, 30):
            promoted = date(hired.year + 2, hired.month, hired.day)
            salary_history.append((salary_id, i, money(base * Decimal("0.85")), "RUB", hired, promoted))
            salary_id += 1
            salary_history.append((salary_id, i, base, "RUB", promoted, terminated))
        else:
            salary_history.append((salary_id, i, base, "RUB", hired, terminated))
        salary_id += 1
    insert(cur, "hr.salary_history",
           ["id", "employee_id", "amount", "currency", "valid_from", "valid_to"], salary_history)

    # Один сотрудник намеренно получает больше руководителя — для задачи self-join.
    cur.execute(
        "UPDATE hr.salary_history SET amount = 260000 "
        "WHERE employee_id = 12 AND valid_to IS NULL"
    )

    salaries = []
    salary_row_id = 1
    for emp in employees:
        i, hired, terminated = emp[0], emp[6], emp[7]
        current = max(
            (row for row in salary_history if row[1] == i),
            key=lambda row: row[4],
        )[2]
        for month in range(1, 13):
            period = date(2025, month, 1)
            if hired > date(2025, month, 28):
                continue
            if terminated and terminated < period:
                continue
            bonus = money(current * Decimal("0.1")) if (i + month) % 5 == 0 else Decimal("0.00")
            deductions = money(current * Decimal("0.13"))
            salaries.append((salary_row_id, i, period, current, bonus, deductions))
            salary_row_id += 1
    insert(cur, "hr.salaries",
           ["id", "employee_id", "period", "base_amount", "bonus_amount", "deductions"], salaries)

    projects = [
        (1, "Платформа заказов", 2, date(2025, 1, 15), date(2025, 8, 31), money(3000000)),
        (2, "Хранилище данных", 3, date(2025, 2, 1), None, money(2500000)),
        (3, "Редизайн витрины", 5, date(2025, 3, 1), date(2025, 7, 31), money(900000)),
        (4, "CRM миграция", 4, date(2025, 1, 10), date(2025, 6, 30), money(1200000)),
        (5, "Найм 2025", 6, date(2025, 1, 1), None, money(400000)),
        (6, "Финансовый контроль", 7, date(2025, 4, 1), None, money(700000)),
        (7, "Поддержка 24/7", 8, date(2025, 2, 15), None, money(800000)),
        (8, "ML-рекомендации", 3, date(2025, 5, 1), None, money(1800000)),
        (9, "Партнёрский портал", 2, date(2025, 6, 1), None, money(1100000)),
        (10, "Аудит безопасности", 1, date(2025, 9, 1), None, money(600000)),
    ]
    insert(cur, "hr.projects",
           ["id", "name", "department_id", "started_on", "ended_on", "budget"], projects)

    members = []
    seen_members: set[tuple[int, int]] = set()
    for i in range(1, 200):
        project_id = 1 + (i % 10)
        employee_id = 9 + (i * 3) % 31
        pair = (project_id, employee_id)
        if pair in seen_members:
            continue
        seen_members.add(pair)
        members.append((project_id, employee_id, ["developer", "analyst", "owner"][i % 3],
                        date(2025, 1, 1) + timedelta(days=i % 120),
                        None if i % 4 else date(2025, 9, 30),
                        Decimal("0.20") + Decimal(i % 5) * Decimal("0.10")))
        if len(members) == 80:
            break
    insert(cur, "hr.project_members",
           ["project_id", "employee_id", "role", "joined_on", "left_on", "allocation"], members)

    time_entries = []
    for i in range(1, 801):
        employee_id = 9 + (i * 7) % 31
        work_date = date(2025, 1, 1) + timedelta(days=(i * 3) % 365)
        weekend = work_date.weekday() >= 5
        hours = Decimal("6.00") + Decimal(i % 4)
        entry_type = "overtime" if weekend else ("training" if i % 11 == 0 else "work")
        time_entries.append((
            i, employee_id, work_date, hours,
            1 + (i % 10) if i % 5 else None, entry_type,
        ))
    insert(cur, "hr.time_entries",
           ["id", "employee_id", "work_date", "hours", "project_id", "entry_type"], time_entries)

    vacations = []
    for i in range(1, 41):
        starts = date(2025, 1 + (i * 2) % 11, 1 + i % 20)
        length = 3 + i % 10
        vacations.append((i, i, starts, starts + timedelta(days=length),
                          ["annual", "sick", "unpaid", "parental"][i % 4], i % 8 != 0))
    insert(cur, "hr.vacations",
           ["id", "employee_id", "starts_on", "ends_on", "kind", "approved"], vacations)

    reviews = []
    for i in range(1, 61):
        employee_id = 9 + (i % 31)
        reviewer = {2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8}[
            next(row[3] for row in employees if row[0] == employee_id)
        ]
        reviews.append((i, employee_id, date(2025, 1 + i % 11, 1 + i % 27),
                        Decimal(str(1 + (i % 9) * 0.5)), reviewer))
    insert(cur, "hr.performance_reviews",
           ["id", "employee_id", "review_date", "score", "reviewer_id"], reviews)

    holidays = {
        (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8),
        (2, 23), (3, 8), (5, 1), (5, 9), (6, 12), (11, 4),
    }
    calendar = []
    day = date(2024, 1, 1)
    while day <= date(2025, 12, 31):
        working = day.weekday() < 5 and (day.month, day.day) not in holidays
        calendar.append((day, working, Decimal("8.00") if working else Decimal("0.00")))
        day += timedelta(days=1)
    insert(cur, "hr.work_calendar", ["day", "is_working", "planned_hours"], calendar)


def seed_fintech(cur) -> None:
    users = []
    for i in range(1, 31):
        users.append((
            i, f"client{i:02d}@example.com", f"{FIRST[(i * 3) % 20]} {LAST[(i * 5) % 20]}",
            COUNTRIES[i % len(COUNTRIES)], dt(2024, 1, 10) + timedelta(days=i * 9),
            ["verified", "verified", "pending", "rejected"][i % 4],
        ))
    insert(cur, "fintech.users", ["id", "email", "full_name", "country", "created_at", "kyc_status"], users)

    account_types = [
        (1, "asset", "Актив", "debit"),
        (2, "liability", "Обязательство", "credit"),
        (3, "income", "Доход", "credit"),
        (4, "expense", "Расход", "debit"),
    ]
    insert(cur, "fintech.account_types", ["id", "code", "name", "normal_balance"], account_types)

    accounts = []
    for i in range(1, 81):
        currency = ["RUB", "USD", "EUR"][i % 3]
        accounts.append((
            i, 1 + (i % 30), 1 + (i % 4), currency,
            dt(2024, 1, 1) + timedelta(days=i * 3),
            None, "frozen" if i % 17 == 0 else "active",
        ))
    insert(cur, "fintech.accounts",
           ["id", "user_id", "account_type_id", "currency", "opened_at", "closed_at", "status"], accounts)
    account_currency = {row[0]: row[3] for row in accounts}

    merchant_categories = [
        (1, "Продукты"), (2, "Транспорт"), (3, "Развлечения"), (4, "Здоровье"),
        (5, "Образование"), (6, "Путешествия"), (7, "Жильё"), (8, "Прочее"),
    ]
    insert(cur, "fintech.merchant_categories", ["id", "name"], merchant_categories)

    merchants = []
    for i in range(1, 21):
        merchants.append((i, f"Merchant {i:02d}", 1 + (i % 8), COUNTRIES[i % len(COUNTRIES)],
                          dt(2024, 1, 1)))
    insert(cur, "fintech.merchants",
           ["id", "name", "category_id", "country", "created_at"], merchants)

    categories = [
        (1, "Переводы", None), (2, "Покупки", None), (3, "Зарплата", None),
        (4, "Подписки", 2), (5, "Рестораны", 2), (6, "Коммунальные", 2),
        (7, "Возвраты", 1), (8, "Инвестиции", None),
    ]
    insert(cur, "fintech.transaction_categories", ["id", "name", "parent_id"], categories)

    transactions = []
    for i in range(1, 301):
        account_id = 1 + (i * 3) % 80
        counterparty = 1 + (i * 7 + 11) % 80
        if counterparty == account_id:
            counterparty = 1 + counterparty % 80
        status = "completed" if i <= 240 else ("pending" if i <= 270 else ("failed" if i <= 290 else "reversed"))
        amount = money(100 + (i * 137) % 9000)
        occurred = dt(2025, 1, 1, 8) + timedelta(hours=i * 9)
        transactions.append((
            i, f"tx-{i:05d}", account_id, counterparty, amount,
            account_currency[account_id],
            "debit" if i % 2 else "credit", status, occurred,
            1 + (i % 20) if i % 3 == 0 else None,
            1 + (i % 8), f"Операция №{i}",
        ))
    insert(cur, "fintech.transactions",
           ["id", "idempotency_key", "account_id", "counterparty_account_id", "amount",
            "currency", "direction", "status", "occurred_at", "merchant_id", "category_id",
            "description"], transactions)

    cards = []
    for i in range(1, 41):
        cards.append((i, i, f"{i:04d}", ["visa", "mastercard", "mir"][i % 3],
                      "blocked" if i % 13 == 0 else "active",
                      date(2024, 1, 1) + timedelta(days=i * 5)))
    insert(cur, "fintech.cards",
           ["id", "account_id", "last4", "network", "status", "issued_at"], cards)

    rates = []
    rate_id = 1
    for as_of in (date(2025, 1, 1), date(2025, 6, 1), date(2025, 12, 1)):
        for base, quote, rate in (
            ("USD", "RUB", "92.500000"), ("EUR", "RUB", "100.200000"),
            ("USD", "EUR", "0.923000"), ("EUR", "USD", "1.083000"),
        ):
            rates.append((rate_id, base, quote, Decimal(rate), as_of))
            rate_id += 1
    insert(cur, "fintech.currency_rates",
           ["id", "base_currency", "quote_currency", "rate", "as_of"], rates)

    ledger = []
    ledger_id = 1
    for tx in transactions:
        tx_id, account_id, counterparty, amount, currency, status, occurred = (
            tx[0], tx[2], tx[3], tx[4], tx[5], tx[7], tx[8],
        )
        if status != "completed":
            continue
        ledger.append((ledger_id, tx_id, account_id, "debit", amount, currency, occurred))
        ledger_id += 1
        ledger.append((ledger_id, tx_id, counterparty, "credit", amount, currency, occurred))
        ledger_id += 1
    insert(cur, "fintech.ledger_entries",
           ["id", "transaction_id", "account_id", "direction", "amount", "currency",
            "created_at"], ledger)

    kyc = []
    for i in range(1, 41):
        kyc.append((i, 1 + (i % 30), ["passport", "selfie", "address_proof"][i % 3],
                    ["approved", "pending", "rejected"][i % 3],
                    None if i % 3 == 1 else dt(2025, 2, 1) + timedelta(days=i),
                    Jsonb({"synthetic": True, "issuer": "lab"})))
    insert(cur, "fintech.kyc_documents",
           ["id", "user_id", "doc_type", "status", "reviewed_at", "meta"], kyc)

    fraud = []
    for i in range(1, 21):
        fraud.append((i, 1 + (i * 11) % 300, ["velocity", "geo", "amount"][i % 3],
                      money(50 + i * 2), dt(2025, 3, 1) + timedelta(days=i)))
    insert(cur, "fintech.fraud_events",
           ["id", "transaction_id", "rule_code", "score", "detected_at"], fraud)

    status_history = []
    history_id = 1
    for tx in transactions:
        tx_id, occurred, status = tx[0], tx[8], tx[7]
        status_history.append((history_id, tx_id, "pending", occurred))
        history_id += 1
        if status != "pending":
            status_history.append((history_id, tx_id, status, occurred + timedelta(minutes=5)))
            history_id += 1
    insert(cur, "fintech.transaction_status_history",
           ["id", "transaction_id", "status", "changed_at"], status_history)

    batches = []
    for i in range(1, 11):
        started = dt(2025, 1, 1) + timedelta(days=i)
        batches.append((i, ["bank", "card", "partner"][i % 3], started,
                        started + timedelta(minutes=5 + i), 1000 + i * 10,
                        i % 7, f"batch-{i:03d}"))
    insert(cur, "fintech.ingestion_batches",
           ["id", "source", "started_at", "finished_at", "rows_ok", "rows_failed",
            "idempotency_key"], batches)


def seed_logistics(cur) -> None:
    customers = []
    for i in range(1, 41):
        customers.append((i, f"Клиент {i:02d}", COUNTRIES[i % len(COUNTRIES)],
                          dt(2024, 1, 1) + timedelta(days=i * 7)))
    insert(cur, "logistics.customers", ["id", "name", "country", "created_at"], customers)

    warehouses = [
        (1, "MSK-1", "Москва", 5000), (2, "SPB-1", "Санкт-Петербург", 3000),
        (3, "KZN-1", "Казань", 2000), (4, "NSK-1", "Новосибирск", 2500),
        (5, "EKB-1", "Екатеринбург", 1800),
    ]
    insert(cur, "logistics.warehouses", ["id", "code", "city", "capacity"], warehouses)

    vehicles = []
    for i in range(1, 11):
        vehicles.append((i, f"A{i:03d}AA", ["van", "truck", "bike"][i % 3],
                         500 + i * 100, 1 + (i % 5)))
    insert(cur, "logistics.vehicles",
           ["id", "plate", "kind", "capacity_kg", "warehouse_id"], vehicles)

    drivers = []
    for i in range(1, 11):
        drivers.append((i, f"Водитель {i:02d}", f"DL-{i:04d}", 1 + (i % 5),
                        date(2020, 1, 1) + timedelta(days=i * 30)))
    insert(cur, "logistics.drivers",
           ["id", "full_name", "license_no", "warehouse_id", "hired_at"], drivers)

    routes = []
    for i in range(1, 21):
        started = dt(2025, 1, 1, 7) + timedelta(days=i * 10)
        status = "completed" if i <= 14 else ("active" if i <= 18 else "planned")
        routes.append((i, 1 + (i % 10), 1 + (i % 10), started,
                       started + timedelta(hours=9) if status == "completed" else None,
                       status))
    insert(cur, "logistics.routes",
           ["id", "vehicle_id", "driver_id", "started_at", "finished_at", "status"], routes)

    route_points = []
    point_id = 1
    for route_id in range(1, 21):
        for seq_no in range(1, 6):
            planned = dt(2025, 1, 1, 8) + timedelta(days=route_id * 10, hours=seq_no)
            actual = planned + timedelta(minutes=10 + seq_no * 3) if route_id <= 14 else None
            route_points.append((point_id, route_id, seq_no, CITIES[(route_id + seq_no) % len(CITIES)],
                                 planned, actual, "pickup" if seq_no == 1 else "dropoff"))
            point_id += 1
    insert(cur, "logistics.route_points",
           ["id", "route_id", "seq_no", "city", "planned_at", "actual_at", "kind"], route_points)

    shipments = []
    shipment_status: dict[int, str] = {}
    for i in range(1, 121):
        status = ["delivered", "delivered", "in_transit", "created", "failed", "returned"][i % 6]
        created = dt(2025, 1, 1, 9) + timedelta(days=i * 3, hours=i % 12)
        promised = created + timedelta(days=3)
        shipments.append((
            i, f"TRK{i:06d}", 1 + (i % 40), 1 + (i % 5),
            1 + (i % 20) if i <= 100 else None, status, promised, created,
        ))
        shipment_status[i] = status
    insert(cur, "logistics.shipments",
           ["id", "tracking_no", "customer_id", "warehouse_id", "route_id", "status",
            "promised_at", "created_at"], shipments)

    packages = []
    package_status: dict[int, str] = {}
    for i in range(1, 201):
        shipment_id = 1 + (i % 120)
        status = {"delivered": "delivered", "returned": "delivered", "failed": "in_transit"}.get(
            shipment_status[shipment_id], "in_transit"
        )
        packages.append((i, shipment_id, money(0.5 + (i * 7) % 20),
                         f"{20 + i % 40}x{15 + i % 30}x{10 + i % 20} см", status))
        package_status[i] = status
    insert(cur, "logistics.packages",
           ["id", "shipment_id", "weight_kg", "dimensions", "status"], packages)

    shipment_events = []
    event_id = 1
    for shipment_id in range(1, 121):
        created = dt(2025, 1, 1, 9) + timedelta(days=shipment_id * 3, hours=shipment_id % 12)
        status = shipment_status[shipment_id]
        if status == "delivered":
            types = ["created", "picked_up", "in_transit", "out_for_delivery", "delivered", "delivered"]
        elif status == "failed":
            types = ["created", "picked_up", "in_transit", "out_for_delivery", "failed", "in_transit"]
        elif status == "returned":
            types = ["created", "picked_up", "in_transit", "out_for_delivery", "delivered", "returned"]
        elif status == "in_transit":
            types = ["created", "picked_up", "in_transit", "in_transit", "in_transit", "in_transit"]
        else:
            types = ["created", "created", "created", "created", "created", "created"]
        for seq, event_type in enumerate(types):
            event_time = created + timedelta(hours=seq * 6)
            late = timedelta(days=1) if shipment_id % 7 == 0 and seq > 2 else timedelta(0)
            shipment_events.append((
                event_id, shipment_id, event_type, event_time, event_time + late,
                Jsonb({"seq": seq, "late": bool(late)}),
            ))
            event_id += 1
    insert(cur, "logistics.shipment_events",
           ["id", "shipment_id", "event_type", "event_time", "ingestion_time", "payload"],
           shipment_events)

    package_events = []
    package_event_id = 1
    for package_id in range(1, 201):
        base = dt(2025, 1, 2, 8) + timedelta(days=package_id % 120)
        for seq, event_type in enumerate(("packed", "in_transit")):
            package_events.append((
                package_event_id, package_id, event_type,
                base + timedelta(hours=seq * 8),
                base + timedelta(hours=seq * 8 + (1 if package_id % 9 == 0 else 0)),
            ))
            package_event_id += 1
    insert(cur, "logistics.package_events",
           ["id", "package_id", "event_type", "event_time", "ingestion_time"], package_events)

    attempts = []
    attempt_id = 1
    for shipment_id in range(1, 121):
        if shipment_status[shipment_id] not in ("delivered", "failed"):
            continue
        count = 1 + shipment_id % 3
        for seq in range(count):
            outcome = "delivered" if shipment_status[shipment_id] == "delivered" and seq == count - 1 else (
                "absent" if seq % 2 == 0 else "wrong_address"
            )
            attempts.append((
                attempt_id, shipment_id,
                dt(2025, 1, 4, 10) + timedelta(days=shipment_id * 3, hours=seq * 8),
                outcome, 1 + (shipment_id % 10) if seq % 2 else None,
            ))
            attempt_id += 1
            if len(attempts) == 60:
                break
        if len(attempts) == 60:
            break
    insert(cur, "logistics.delivery_attempts",
           ["id", "shipment_id", "attempted_at", "outcome", "courier_id"], attempts)


SEEDERS = [seed_ecommerce, seed_hr, seed_fintech, seed_logistics]


def seed_all(engine) -> None:
    with engine.begin() as conn:
        raw = conn.connection.driver_connection
        with raw.cursor() as cur:
            for seeder in SEEDERS:
                seeder(cur)
