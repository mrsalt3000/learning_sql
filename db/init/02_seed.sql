-- Детерминированная генерация данных (~16.1 млн строк).
-- Объём: customers 200k, products 120k, orders 1.5M, order_items 5M, events 9M.

SET client_min_messages = warning;
SELECT setseed(0.4242);

-- 200 000 клиентов -----------------------------------------------------------
INSERT INTO customers (id, email, full_name, country, is_active, created_at)
SELECT g,
       'user' || g || '@example.com',
       (ARRAY['Алексей','Мария','Иван','Ольга','Дмитрий','Анна','Сергей','Елена','Павел','Ксения'])[1 + (g % 10)]
         || ' ' ||
       (ARRAY['Иванов','Петрова','Смирнов','Кузнецова','Попов','Соколова','Лебедев','Новикова','Морозов','Волкова'])[1 + (g % 10)],
       (ARRAY['RU','KZ','BY','DE','US','ES'])[1 + (g % 6)],
       random() < 0.85,
       '2024-01-01'::timestamptz + random() * interval '700 days'
FROM generate_series(1, 200000) AS g;

-- IP-адреса: часть клиентов сидит в подсети 10.42.0.0/16 (для SP-GiST).
UPDATE customers
SET last_ip = CASE
    WHEN id % 64 = 0
        THEN ('10.42.' || ((id / 64) % 256) || '.' || (id % 256))::inet
    ELSE ('192.168.' || ((id / 256) % 256) || '.' || (id % 256))::inet
END;

-- 120 000 товаров ------------------------------------------------------------
INSERT INTO products (id, category_id, name, price, is_active, created_at)
SELECT g,
       ((g - 1) % 12 + 1)::smallint,
       (ARRAY['Смартфон','Ноутбук','Наушники','Клавиатура','Монитор','Кофемолка',
              'Пылесос','Лампа','Кресло','Рюкзак','Термокружка','Часы'])[(g - 1) % 12 + 1]
         || ' ' ||
       (ARRAY['Aurora','Vector','Nimbus','Orion','Atlas'])[1 + floor(random() * 5)::int]
         || ' ' || lpad((g % 100000)::text, 6, '0'),
       round((random() * 900 + 5)::numeric, 2),
       random() < 0.9,
       '2024-01-01'::timestamptz + random() * interval '700 days'
FROM generate_series(1, 120000) AS g;

-- Атрибуты для GIN по jsonb и теги для GIN по массивам.
UPDATE products
SET attributes = jsonb_build_object(
        'color', (ARRAY['black','white','silver','blue','red'])[1 + (id % 5)],
        'wireless', (id % 2 = 0),
        'memory', (ARRAY[128, 256, 512, 1024])[1 + (id % 4)]
    ),
    tags = ARRAY[
        (ARRAY['wireless','premium','sale','new'])[1 + (id % 4)],
        (ARRAY['home','office','travel'])[1 + (id % 3)],
        (ARRAY['black','white','silver'])[1 + ((id / 3) % 3)]
    ];

-- 1 500 000 заказов ----------------------------------------------------------
INSERT INTO orders (id, customer_id, status, total_amount, created_at)
SELECT g,
       1 + floor(random() * 200000)::int,
       CASE
           WHEN r < 0.62 THEN 'paid'       -- ~62%
           WHEN r < 0.92 THEN 'shipped'    -- ~30%
           WHEN r < 0.97 THEN 'pending'    -- ~5%
           ELSE 'cancelled'                -- ~3%
       END,
       round((random() * 1200 + 10)::numeric, 2),
       '2023-12-01'::timestamptz + random() * interval '1095 days'
FROM (SELECT g, random() AS r FROM generate_series(1, 1500000) AS g) AS s;

-- 5 000 000 позиций заказов (по 3–4 строки на заказ) -------------------------
INSERT INTO order_items (id, order_id, product_id, quantity, unit_price)
SELECT g,
       1 + ((g - 1) % 1500000),
       1 + floor(random() * 120000)::int,
       1 + floor(random() * 5)::int,
       round((random() * 900 + 5)::numeric, 2)
FROM generate_series(1, 5000000) AS g;

-- 9 000 000 событий: created_at монотонно растёт вместе с id,
-- поэтому BRIN-индекс на created_at здесь работает идеально.
INSERT INTO events (id, user_id, event_type, amount, created_at)
SELECT g,
       CASE WHEN random() < 0.9 THEN 1 + floor(random() * 200000)::int END,
       (ARRAY['view','search','add_to_cart','checkout','payment','refund','login','logout'])[1 + floor(random() * 8)::int],
       CASE WHEN random() < 0.5 THEN round((random() * 500)::numeric, 2) END,
       '2026-09-01'::timestamptz + (g - 1) * interval '0.8 second'
FROM generate_series(1, 9000000) AS g;

-- 300 000 бронирований с диапазоном времени (для GiST).
INSERT INTO reservations (id, customer_id, room_id, booking_period, status)
SELECT g,
       1 + floor(random() * 200000)::int,
       1 + floor(random() * 50)::int,
       tstzrange(s, s + (1 + g % 8) * interval '1 hour'),
       (ARRAY['confirmed','pending','cancelled'])[1 + (g % 3)]
FROM (
    SELECT g, '2026-01-01'::timestamptz + random() * interval '365 days' AS s
    FROM generate_series(1, 300000) AS g
) AS x;

-- Статистика и карта видимости: без этого Index Only Scan будет ходить в heap.
VACUUM (ANALYZE) categories;
VACUUM (ANALYZE) customers;
VACUUM (ANALYZE) products;
VACUUM (ANALYZE) orders;
VACUUM (ANALYZE) order_items;
VACUUM (ANALYZE) events;
VACUUM (ANALYZE) reservations;

SELECT 'seed done' AS status,
       (SELECT count(*) FROM customers)   AS customers,
       (SELECT count(*) FROM products)    AS products,
       (SELECT count(*) FROM orders)      AS orders,
       (SELECT count(*) FROM order_items) AS order_items,
       (SELECT count(*) FROM events)      AS events,
       (SELECT count(*) FROM reservations) AS reservations;
