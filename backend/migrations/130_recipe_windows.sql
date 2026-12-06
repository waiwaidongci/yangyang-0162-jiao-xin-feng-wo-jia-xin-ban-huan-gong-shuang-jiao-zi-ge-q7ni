CREATE TABLE bonding_recipes (
    code text PRIMARY KEY,
    substrate text NOT NULL CHECK (substrate IN ('kraft','aluminium')),
    top_lot text NOT NULL REFERENCES adhesive_lots(code),
    bottom_lot text NOT NULL REFERENCES adhesive_lots(code),
    top_gsm double precision NOT NULL CHECK (top_gsm BETWEEN 20 AND 250),
    bottom_gsm double precision NOT NULL CHECK (bottom_gsm BETWEEN 20 AND 250),
    min_peel_n double precision NOT NULL CHECK (min_peel_n > 0),
    model_job_id uuid REFERENCES worker_jobs(id),
    CHECK (top_lot <> bottom_lot)
);
CREATE TABLE bonding_windows (
    code text PRIMARY KEY,
    recipe_code text NOT NULL REFERENCES bonding_recipes(code),
    model_job_id uuid NOT NULL REFERENCES worker_jobs(id),
    opens_on date NOT NULL,
    closes_on date NOT NULL,
    area_limit_m2 integer NOT NULL CHECK (area_limit_m2 > 0),
    review_ref text UNIQUE NOT NULL,
    issued_by bigint NOT NULL REFERENCES app_users(id),
    CHECK (closes_on >= opens_on)
);
