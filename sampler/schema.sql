-- Snapshot store for space_monitor. Host port 15432 on fru-postgres.
-- One sampled_at value is shared by every row of a pass.

CREATE TABLE IF NOT EXISTS path_samples (
    sampled_at timestamptz NOT NULL,
    path text NOT NULL,
    category text NOT NULL,
    bytes bigint NOT NULL,
    UNIQUE (sampled_at, path)
);

CREATE TABLE IF NOT EXISTS rankings (
    sampled_at timestamptz PRIMARY KEY,
    period_minutes integer NOT NULL,
    top_n integer NOT NULL,
    window_start timestamptz,
    window_end timestamptz,
    items jsonb NOT NULL,
    largest jsonb NOT NULL,
    min_increase_mb integer,
    period_window_start timestamptz,
    period_items jsonb,
    last_specified_period integer
);

-- CREATE TABLE IF NOT EXISTS does not add columns to a table that already exists.
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS min_increase_mb integer;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS period_window_start timestamptz;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS period_items jsonb;
ALTER TABLE rankings ADD COLUMN IF NOT EXISTS last_specified_period integer;
