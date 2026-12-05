-- Учебная схема ecommerce: магазин с заказами, оплатами, возвратами и воронкой.
DROP SCHEMA IF EXISTS ecommerce CASCADE;
CREATE SCHEMA ecommerce;

CREATE TABLE ecommerce.customers (
    id          integer PRIMARY KEY,
    email       text NOT NULL UNIQUE,
    full_name   text NOT NULL,
    country     char(2) NOT NULL,
    is_active   boolean NOT NULL,
    created_at  timestamptz NOT NULL,
    last_ip     inet
);

CREATE TABLE ecommerce.addresses (
    id          integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES ecommerce.customers(id),
    kind        text NOT NULL CHECK (kind IN ('shipping', 'billing')),
    city        text NOT NULL,
    country     char(2) NOT NULL,
    is_default  boolean NOT NULL DEFAULT false
);

CREATE TABLE ecommerce.categories (
    id        smallint PRIMARY KEY,
    name      text NOT NULL UNIQUE,
    parent_id smallint REFERENCES ecommerce.categories(id)
);

CREATE TABLE ecommerce.products (
    id          integer PRIMARY KEY,
    name        text NOT NULL,
    unit_price  numeric(10, 2) NOT NULL CHECK (unit_price >= 0),
    is_active   boolean NOT NULL,
    created_at  timestamptz NOT NULL,
    attributes  jsonb NOT NULL DEFAULT '{}'::jsonb,
    tags        text[] NOT NULL DEFAULT '{}'::text[]
);

CREATE TABLE ecommerce.product_categories (
    product_id  integer NOT NULL REFERENCES ecommerce.products(id),
    category_id smallint NOT NULL REFERENCES ecommerce.categories(id),
    is_primary  boolean NOT NULL DEFAULT false,
    PRIMARY KEY (product_id, category_id)
);

CREATE TABLE ecommerce.inventory (
    product_id integer PRIMARY KEY REFERENCES ecommerce.products(id),
    quantity   integer NOT NULL CHECK (quantity >= 0),
    reserved   integer NOT NULL DEFAULT 0 CHECK (reserved >= 0),
    updated_at timestamptz NOT NULL,
    CHECK (reserved <= quantity)
);

CREATE TABLE ecommerce.coupons (
    id           integer PRIMARY KEY,
    code         text NOT NULL UNIQUE,
    discount_pct numeric(5, 2) NOT NULL CHECK (discount_pct BETWEEN 0 AND 100),
    valid_from   date NOT NULL,
    valid_to     date NOT NULL,
    max_uses     integer NOT NULL CHECK (max_uses > 0),
    is_active    boolean NOT NULL,
    CHECK (valid_to >= valid_from)
);

CREATE TABLE ecommerce.orders (
    id           integer PRIMARY KEY,
    customer_id  integer NOT NULL REFERENCES ecommerce.customers(id),
    status       text NOT NULL CHECK (status IN
                    ('pending', 'paid', 'shipped', 'delivered', 'cancelled', 'refunded')),
    created_at   timestamptz NOT NULL,
    paid_at      timestamptz,
    shipped_at   timestamptz,
    delivered_at timestamptz,
    cancelled_at timestamptz,
    total_amount numeric(12, 2) NOT NULL CHECK (total_amount >= 0),
    coupon_id    integer REFERENCES ecommerce.coupons(id),
    CHECK (delivered_at IS NULL OR delivered_at >= created_at),
    CHECK (shipped_at IS NULL OR shipped_at >= created_at),
    CHECK (paid_at IS NULL OR paid_at >= created_at)
);

CREATE TABLE ecommerce.order_items (
    id         integer PRIMARY KEY,
    order_id   integer NOT NULL REFERENCES ecommerce.orders(id),
    product_id integer NOT NULL REFERENCES ecommerce.products(id),
    quantity   smallint NOT NULL CHECK (quantity > 0),
    unit_price numeric(10, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE ecommerce.payments (
    id           integer PRIMARY KEY,
    order_id     integer NOT NULL REFERENCES ecommerce.orders(id),
    amount       numeric(12, 2) NOT NULL CHECK (amount > 0),
    method       text NOT NULL CHECK (method IN ('card', 'cash', 'transfer', 'wallet')),
    status       text NOT NULL CHECK (status IN ('succeeded', 'failed', 'pending')),
    paid_at      timestamptz,
    external_ref text NOT NULL UNIQUE
);

CREATE TABLE ecommerce.refunds (
    id         integer PRIMARY KEY,
    payment_id integer NOT NULL REFERENCES ecommerce.payments(id),
    amount     numeric(12, 2) NOT NULL CHECK (amount > 0),
    reason     text NOT NULL,
    created_at timestamptz NOT NULL
);

CREATE TABLE ecommerce.reviews (
    id          integer PRIMARY KEY,
    product_id  integer NOT NULL REFERENCES ecommerce.products(id),
    customer_id integer NOT NULL REFERENCES ecommerce.customers(id),
    rating      smallint NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     text,
    created_at  timestamptz NOT NULL,
    UNIQUE (product_id, customer_id)
);

CREATE TABLE ecommerce.order_status_history (
    id         integer PRIMARY KEY,
    order_id   integer NOT NULL REFERENCES ecommerce.orders(id),
    status     text NOT NULL,
    changed_at timestamptz NOT NULL
);

CREATE TABLE ecommerce.carts (
    id                 integer PRIMARY KEY,
    customer_id        integer REFERENCES ecommerce.customers(id),
    created_at         timestamptz NOT NULL,
    converted_order_id integer REFERENCES ecommerce.orders(id)
);

CREATE TABLE ecommerce.cart_items (
    id         integer PRIMARY KEY,
    cart_id    integer NOT NULL REFERENCES ecommerce.carts(id),
    product_id integer NOT NULL REFERENCES ecommerce.products(id),
    quantity   smallint NOT NULL CHECK (quantity > 0),
    added_at   timestamptz NOT NULL
);

CREATE TABLE ecommerce.customer_events (
    id          bigint PRIMARY KEY,
    customer_id integer REFERENCES ecommerce.customers(id),
    session_id  uuid NOT NULL,
    event_type  text NOT NULL CHECK (event_type IN
                    ('view_product', 'add_to_cart', 'checkout', 'purchase', 'search')),
    occurred_at timestamptz NOT NULL,
    properties  jsonb NOT NULL DEFAULT '{}'::jsonb
);

-- Только необходимые индексы: остальные студент проектирует сам.
CREATE INDEX ix_ecommerce_orders_created_at ON ecommerce.orders (created_at);
CREATE INDEX ix_ecommerce_order_items_order_id ON ecommerce.order_items (order_id);
CREATE INDEX ix_ecommerce_product_categories_category_id
    ON ecommerce.product_categories (category_id);
