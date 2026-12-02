-- Схема учебного стенда: интернет-магазин.
-- Намеренно оставлены только индексы первичных ключей и UNIQUE-ограничений:
-- внешние ключи НЕ индексируются, чтобы seq scan и медленные JOIN были видны.

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS bloom;

CREATE TABLE categories (
    id          smallint PRIMARY KEY,
    name        text NOT NULL UNIQUE
);

CREATE TABLE customers (
    id          integer PRIMARY KEY,
    email       text NOT NULL UNIQUE,
    full_name   text NOT NULL,
    country     char(2) NOT NULL,
    is_active   boolean NOT NULL,
    last_ip     inet,
    created_at  timestamptz NOT NULL
);

CREATE TABLE products (
    id          integer PRIMARY KEY,
    category_id smallint NOT NULL REFERENCES categories(id),
    name        text NOT NULL,
    price       numeric(10,2) NOT NULL,
    is_active   boolean NOT NULL,
    attributes  jsonb NOT NULL DEFAULT '{}'::jsonb,
    tags        text[] NOT NULL DEFAULT '{}'::text[],
    created_at  timestamptz NOT NULL
);

CREATE TABLE orders (
    id           integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES customers(id),
    status       text NOT NULL,
    total_amount numeric(12,2) NOT NULL,
    created_at   timestamptz NOT NULL
);

CREATE TABLE order_items (
    id          bigint PRIMARY KEY,
    order_id    integer NOT NULL REFERENCES orders(id),
    product_id  integer NOT NULL REFERENCES products(id),
    quantity    smallint NOT NULL,
    unit_price  numeric(10,2) NOT NULL
);

CREATE TABLE events (
    id          bigint PRIMARY KEY,
    user_id     integer,
    event_type  text NOT NULL,
    amount      numeric(10,2),
    created_at  timestamptz NOT NULL
);

CREATE TABLE reservations (
    id              integer PRIMARY KEY,
    customer_id     integer NOT NULL REFERENCES customers(id),
    room_id         smallint NOT NULL,
    booking_period  tstzrange NOT NULL,
    status          text NOT NULL
);

INSERT INTO categories (id, name) VALUES
    (1,  'Смартфоны'),
    (2,  'Ноутбуки'),
    (3,  'Наушники'),
    (4,  'Клавиатуры'),
    (5,  'Мониторы'),
    (6,  'Бытовая техника'),
    (7,  'Пылесосы'),
    (8,  'Освещение'),
    (9,  'Мебель'),
    (10, 'Рюкзаки'),
    (11, 'Термокружки'),
    (12, 'Часы');
