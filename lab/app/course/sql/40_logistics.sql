-- Учебная схема logistics: склады, маршруты, посылки и события доставки.
DROP SCHEMA IF EXISTS logistics CASCADE;
CREATE SCHEMA logistics;

CREATE TABLE logistics.customers (
    id         integer PRIMARY KEY,
    name       text NOT NULL,
    country    char(2) NOT NULL,
    created_at timestamptz NOT NULL
);

CREATE TABLE logistics.warehouses (
    id       integer PRIMARY KEY,
    code     text NOT NULL UNIQUE,
    city     text NOT NULL,
    capacity integer NOT NULL CHECK (capacity > 0)
);

CREATE TABLE logistics.vehicles (
    id           integer PRIMARY KEY,
    plate        text NOT NULL UNIQUE,
    kind         text NOT NULL CHECK (kind IN ('van', 'truck', 'bike')),
    capacity_kg  integer NOT NULL CHECK (capacity_kg > 0),
    warehouse_id integer NOT NULL REFERENCES logistics.warehouses(id)
);

CREATE TABLE logistics.drivers (
    id           integer PRIMARY KEY,
    full_name    text NOT NULL,
    license_no   text NOT NULL UNIQUE,
    warehouse_id integer NOT NULL REFERENCES logistics.warehouses(id),
    hired_at     date NOT NULL
);

CREATE TABLE logistics.routes (
    id         integer PRIMARY KEY,
    vehicle_id integer NOT NULL REFERENCES logistics.vehicles(id),
    driver_id  integer NOT NULL REFERENCES logistics.drivers(id),
    started_at timestamptz NOT NULL,
    finished_at timestamptz,
    status     text NOT NULL CHECK (status IN ('planned', 'active', 'completed', 'cancelled')),
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE TABLE logistics.route_points (
    id          integer PRIMARY KEY,
    route_id    integer NOT NULL REFERENCES logistics.routes(id),
    seq_no      integer NOT NULL CHECK (seq_no > 0),
    city        text NOT NULL,
    planned_at  timestamptz NOT NULL,
    actual_at   timestamptz,
    kind        text NOT NULL CHECK (kind IN ('pickup', 'dropoff')),
    UNIQUE (route_id, seq_no)
);

CREATE TABLE logistics.shipments (
    id           integer PRIMARY KEY,
    tracking_no  text NOT NULL UNIQUE,
    customer_id  integer NOT NULL REFERENCES logistics.customers(id),
    warehouse_id integer NOT NULL REFERENCES logistics.warehouses(id),
    route_id     integer REFERENCES logistics.routes(id),
    status       text NOT NULL CHECK (status IN
                    ('created', 'in_transit', 'delivered', 'failed', 'returned')),
    promised_at  timestamptz NOT NULL,
    created_at   timestamptz NOT NULL,
    CHECK (promised_at >= created_at)
);

CREATE TABLE logistics.packages (
    id         integer PRIMARY KEY,
    shipment_id integer NOT NULL REFERENCES logistics.shipments(id),
    weight_kg  numeric(6, 2) NOT NULL CHECK (weight_kg > 0),
    dimensions text NOT NULL,
    status     text NOT NULL CHECK (status IN ('packed', 'in_transit', 'delivered', 'lost'))
);

CREATE TABLE logistics.shipment_events (
    id             bigint PRIMARY KEY,
    shipment_id    integer NOT NULL REFERENCES logistics.shipments(id),
    event_type     text NOT NULL CHECK (event_type IN
                    ('created', 'picked_up', 'in_transit', 'out_for_delivery',
                     'delivered', 'failed', 'returned')),
    event_time     timestamptz NOT NULL,
    ingestion_time timestamptz NOT NULL,
    payload        jsonb NOT NULL DEFAULT '{}'::jsonb,
    CHECK (ingestion_time >= event_time)
);

CREATE TABLE logistics.package_events (
    id             bigint PRIMARY KEY,
    package_id     integer NOT NULL REFERENCES logistics.packages(id),
    event_type     text NOT NULL,
    event_time     timestamptz NOT NULL,
    ingestion_time timestamptz NOT NULL,
    CHECK (ingestion_time >= event_time)
);

CREATE TABLE logistics.delivery_attempts (
    id           integer PRIMARY KEY,
    shipment_id  integer NOT NULL REFERENCES logistics.shipments(id),
    attempted_at timestamptz NOT NULL,
    outcome      text NOT NULL CHECK (outcome IN ('delivered', 'absent', 'refused', 'wrong_address')),
    courier_id   integer REFERENCES logistics.drivers(id)
);

CREATE INDEX ix_logistics_shipment_events_shipment_id
    ON logistics.shipment_events (shipment_id);
CREATE INDEX ix_logistics_shipments_created_at ON logistics.shipments (created_at);
