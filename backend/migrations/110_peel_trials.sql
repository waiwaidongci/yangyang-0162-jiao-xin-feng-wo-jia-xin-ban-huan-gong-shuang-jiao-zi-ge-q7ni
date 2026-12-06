CREATE TABLE peel_trials (
    code text PRIMARY KEY,
    substrate text NOT NULL CHECK (substrate IN ('kraft','aluminium')),
    top_gsm double precision NOT NULL CHECK (top_gsm BETWEEN 20 AND 250),
    bottom_gsm double precision NOT NULL CHECK (bottom_gsm BETWEEN 20 AND 250),
    top_peel_n double precision NOT NULL CHECK (top_peel_n > 0),
    bottom_peel_n double precision NOT NULL CHECK (bottom_peel_n > 0),
    evidence_ref text UNIQUE NOT NULL
);
