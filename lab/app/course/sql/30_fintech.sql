-- Учебная схема fintech: многовалютный ledger с двойной записью.
DROP SCHEMA IF EXISTS fintech CASCADE;
CREATE SCHEMA fintech;

CREATE TABLE fintech.users (
    id         integer PRIMARY KEY,
    email      text NOT NULL UNIQUE,
    full_name  text NOT NULL,
    country    char(2) NOT NULL,
    created_at timestamptz NOT NULL,
    kyc_status text NOT NULL CHECK (kyc_status IN ('pending', 'verified', 'rejected'))
);

CREATE TABLE fintech.account_types (
    id            integer PRIMARY KEY,
    code          text NOT NULL UNIQUE,
    name          text NOT NULL,
    normal_balance text NOT NULL CHECK (normal_balance IN ('debit', 'credit'))
);

CREATE TABLE fintech.accounts (
    id              integer PRIMARY KEY,
    user_id         integer NOT NULL REFERENCES fintech.users(id),
    account_type_id integer NOT NULL REFERENCES fintech.account_types(id),
    currency        char(3) NOT NULL,
    opened_at       timestamptz NOT NULL,
    closed_at       timestamptz,
    status          text NOT NULL CHECK (status IN ('active', 'frozen', 'closed')),
    CHECK (closed_at IS NULL OR closed_at >= opened_at)
);

CREATE TABLE fintech.merchant_categories (
    id   integer PRIMARY KEY,
    name text NOT NULL UNIQUE
);

CREATE TABLE fintech.merchants (
    id          integer PRIMARY KEY,
    name        text NOT NULL,
    category_id integer NOT NULL REFERENCES fintech.merchant_categories(id),
    country     char(2) NOT NULL,
    created_at  timestamptz NOT NULL
);

CREATE TABLE fintech.transaction_categories (
    id        integer PRIMARY KEY,
    name      text NOT NULL UNIQUE,
    parent_id integer REFERENCES fintech.transaction_categories(id)
);

CREATE TABLE fintech.transactions (
    id                    integer PRIMARY KEY,
    idempotency_key       text NOT NULL UNIQUE,
    account_id            integer NOT NULL REFERENCES fintech.accounts(id),
    counterparty_account_id integer REFERENCES fintech.accounts(id),
    amount                numeric(14, 2) NOT NULL CHECK (amount > 0),
    currency              char(3) NOT NULL,
    direction             text NOT NULL CHECK (direction IN ('debit', 'credit')),
    status                text NOT NULL CHECK (status IN ('pending', 'completed', 'failed', 'reversed')),
    occurred_at           timestamptz NOT NULL,
    merchant_id           integer REFERENCES fintech.merchants(id),
    category_id           integer REFERENCES fintech.transaction_categories(id),
    description           text NOT NULL,
    CHECK (counterparty_account_id IS NULL OR counterparty_account_id <> account_id)
);

CREATE TABLE fintech.cards (
    id         integer PRIMARY KEY,
    account_id integer NOT NULL REFERENCES fintech.accounts(id),
    last4      char(4) NOT NULL,
    network    text NOT NULL CHECK (network IN ('visa', 'mastercard', 'mir')),
    status     text NOT NULL CHECK (status IN ('active', 'blocked', 'expired')),
    issued_at  date NOT NULL,
    UNIQUE (account_id, last4)
);

CREATE TABLE fintech.currency_rates (
    id             integer PRIMARY KEY,
    base_currency  char(3) NOT NULL,
    quote_currency char(3) NOT NULL,
    rate           numeric(14, 6) NOT NULL CHECK (rate > 0),
    as_of          date NOT NULL,
    UNIQUE (base_currency, quote_currency, as_of)
);

CREATE TABLE fintech.ledger_entries (
    id             bigint PRIMARY KEY,
    transaction_id integer NOT NULL REFERENCES fintech.transactions(id),
    account_id     integer NOT NULL REFERENCES fintech.accounts(id),
    direction      text NOT NULL CHECK (direction IN ('debit', 'credit')),
    amount         numeric(14, 2) NOT NULL CHECK (amount > 0),
    currency       char(3) NOT NULL,
    created_at     timestamptz NOT NULL
);

CREATE TABLE fintech.kyc_documents (
    id          integer PRIMARY KEY,
    user_id     integer NOT NULL REFERENCES fintech.users(id),
    doc_type    text NOT NULL CHECK (doc_type IN ('passport', 'selfie', 'address_proof')),
    status      text NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
    reviewed_at timestamptz,
    meta        jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE fintech.fraud_events (
    id             integer PRIMARY KEY,
    transaction_id integer NOT NULL REFERENCES fintech.transactions(id),
    rule_code      text NOT NULL,
    score          numeric(5, 2) NOT NULL CHECK (score BETWEEN 0 AND 100),
    detected_at    timestamptz NOT NULL
);

CREATE TABLE fintech.transaction_status_history (
    id             integer PRIMARY KEY,
    transaction_id integer NOT NULL REFERENCES fintech.transactions(id),
    status         text NOT NULL,
    changed_at     timestamptz NOT NULL
);

CREATE TABLE fintech.ingestion_batches (
    id              integer PRIMARY KEY,
    source          text NOT NULL,
    started_at      timestamptz NOT NULL,
    finished_at     timestamptz,
    rows_ok         integer NOT NULL DEFAULT 0 CHECK (rows_ok >= 0),
    rows_failed     integer NOT NULL DEFAULT 0 CHECK (rows_failed >= 0),
    idempotency_key text NOT NULL UNIQUE,
    CHECK (finished_at IS NULL OR finished_at >= started_at)
);

CREATE INDEX ix_fintech_transactions_occurred_at ON fintech.transactions (occurred_at);
CREATE INDEX ix_fintech_ledger_entries_transaction_id
    ON fintech.ledger_entries (transaction_id);
