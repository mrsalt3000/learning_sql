-- Служебная схема тренажёра: версия данных и прогресс.
CREATE SCHEMA IF NOT EXISTS course;

CREATE TABLE IF NOT EXISTS course.meta (
    key   text PRIMARY KEY,
    value text NOT NULL
);

CREATE TABLE IF NOT EXISTS course.progress (
    task_id   text PRIMARY KEY,
    solved_at timestamptz NOT NULL DEFAULT now()
);
