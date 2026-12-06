CREATE TABLE panel_issues (
    code text PRIMARY KEY,
    window_code text NOT NULL REFERENCES bonding_windows(code),
    press_order text NOT NULL UNIQUE,
    work_day date NOT NULL,
    allocated_m2 integer NOT NULL CHECK (allocated_m2 > 0),
    consumed_m2 integer CHECK (consumed_m2 BETWEEN 0 AND allocated_m2),
    issue_ref text UNIQUE,
    closed_at timestamptz,
    CHECK ((closed_at IS NULL AND consumed_m2 IS NULL AND issue_ref IS NULL)
        OR (closed_at IS NOT NULL AND consumed_m2 IS NOT NULL AND issue_ref IS NOT NULL))
);
