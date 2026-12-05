-- Учебная схема hr: оргструктура, история занятости, начисления и время.
DROP SCHEMA IF EXISTS hr CASCADE;
CREATE SCHEMA hr;

CREATE TABLE hr.departments (
    id         integer PRIMARY KEY,
    name       text NOT NULL UNIQUE,
    parent_id  integer REFERENCES hr.departments(id),
    created_at date NOT NULL
);

CREATE TABLE hr.positions (
    id          integer PRIMARY KEY,
    title       text NOT NULL UNIQUE,
    grade       text NOT NULL CHECK (grade IN ('J', 'M', 'S', 'E')),
    min_salary  numeric(12, 2) NOT NULL CHECK (min_salary >= 0),
    max_salary  numeric(12, 2) NOT NULL CHECK (max_salary >= min_salary)
);

CREATE TABLE hr.employees (
    id            integer PRIMARY KEY,
    full_name     text NOT NULL,
    email         text NOT NULL UNIQUE,
    department_id integer NOT NULL REFERENCES hr.departments(id),
    position_id   integer NOT NULL REFERENCES hr.positions(id),
    manager_id    integer REFERENCES hr.employees(id),
    hired_at      date NOT NULL,
    terminated_at date,
    birth_date    date NOT NULL,
    country       char(2) NOT NULL,
    CHECK (manager_id IS NULL OR manager_id <> id),
    CHECK (terminated_at IS NULL OR terminated_at >= hired_at)
);

CREATE TABLE hr.employment_history (
    id            integer PRIMARY KEY,
    employee_id   integer NOT NULL REFERENCES hr.employees(id),
    department_id integer NOT NULL REFERENCES hr.departments(id),
    position_id   integer NOT NULL REFERENCES hr.positions(id),
    valid_from    date NOT NULL,
    valid_to      date,
    fte           numeric(3, 2) NOT NULL CHECK (fte > 0 AND fte <= 1),
    CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE hr.salary_history (
    id          integer PRIMARY KEY,
    employee_id integer NOT NULL REFERENCES hr.employees(id),
    amount      numeric(12, 2) NOT NULL CHECK (amount > 0),
    currency    char(3) NOT NULL DEFAULT 'RUB',
    valid_from  date NOT NULL,
    valid_to    date,
    CHECK (valid_to IS NULL OR valid_to > valid_from)
);

CREATE TABLE hr.salaries (
    id           integer PRIMARY KEY,
    employee_id  integer NOT NULL REFERENCES hr.employees(id),
    period       date NOT NULL,
    base_amount  numeric(12, 2) NOT NULL CHECK (base_amount >= 0),
    bonus_amount numeric(12, 2) NOT NULL DEFAULT 0 CHECK (bonus_amount >= 0),
    deductions   numeric(12, 2) NOT NULL DEFAULT 0 CHECK (deductions >= 0),
    UNIQUE (employee_id, period)
);

CREATE TABLE hr.projects (
    id            integer PRIMARY KEY,
    name          text NOT NULL,
    department_id integer NOT NULL REFERENCES hr.departments(id),
    started_on    date NOT NULL,
    ended_on      date,
    budget        numeric(14, 2) NOT NULL CHECK (budget >= 0),
    CHECK (ended_on IS NULL OR ended_on >= started_on)
);

CREATE TABLE hr.project_members (
    project_id  integer NOT NULL REFERENCES hr.projects(id),
    employee_id integer NOT NULL REFERENCES hr.employees(id),
    role        text NOT NULL,
    joined_on   date NOT NULL,
    left_on     date,
    allocation  numeric(3, 2) NOT NULL CHECK (allocation > 0 AND allocation <= 1),
    PRIMARY KEY (project_id, employee_id),
    CHECK (left_on IS NULL OR left_on >= joined_on)
);

CREATE TABLE hr.time_entries (
    id          integer PRIMARY KEY,
    employee_id integer NOT NULL REFERENCES hr.employees(id),
    work_date   date NOT NULL,
    hours       numeric(4, 2) NOT NULL CHECK (hours > 0 AND hours <= 24),
    project_id  integer REFERENCES hr.projects(id),
    entry_type  text NOT NULL CHECK (entry_type IN ('work', 'overtime', 'training'))
);

CREATE TABLE hr.vacations (
    id          integer PRIMARY KEY,
    employee_id integer NOT NULL REFERENCES hr.employees(id),
    starts_on   date NOT NULL,
    ends_on     date NOT NULL,
    kind        text NOT NULL CHECK (kind IN ('annual', 'unpaid', 'sick', 'parental')),
    approved    boolean NOT NULL,
    CHECK (ends_on >= starts_on)
);

CREATE TABLE hr.performance_reviews (
    id          integer PRIMARY KEY,
    employee_id integer NOT NULL REFERENCES hr.employees(id),
    review_date date NOT NULL,
    score       numeric(3, 1) NOT NULL CHECK (score BETWEEN 1 AND 5),
    reviewer_id integer NOT NULL REFERENCES hr.employees(id),
    CHECK (reviewer_id <> employee_id)
);

CREATE TABLE hr.work_calendar (
    day           date PRIMARY KEY,
    is_working    boolean NOT NULL,
    planned_hours numeric(4, 2) NOT NULL CHECK (planned_hours >= 0)
);

CREATE INDEX ix_hr_employees_department_id ON hr.employees (department_id);
CREATE INDEX ix_hr_time_entries_employee_date ON hr.time_entries (employee_id, work_date);
