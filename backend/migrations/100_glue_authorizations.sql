CREATE TABLE adhesive_lots (
    code text PRIMARY KEY,
    supplier text NOT NULL,
    lot_sheet text UNIQUE NOT NULL
);
CREATE TABLE permitted_faces (
    lot_code text NOT NULL REFERENCES adhesive_lots(code),
    substrate text NOT NULL CHECK (substrate IN ('kraft','aluminium')),
    face text NOT NULL CHECK (face IN ('top','bottom')),
    expires_on date NOT NULL,
    approval_ref text UNIQUE NOT NULL,
    PRIMARY KEY (lot_code,substrate,face)
);
