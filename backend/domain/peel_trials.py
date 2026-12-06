from hashlib import sha256
import json
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from domain.adhesive_lots import Code, Proof, Substrate

Gsm = Annotated[float, Field(ge=20, le=250, allow_inf_nan=False)]
Measured = Annotated[float, Field(gt=0, le=1000, allow_inf_nan=False)]


class TrialInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    substrate: Substrate
    top_gsm: Gsm
    bottom_gsm: Gsm
    top_peel_n: Measured
    bottom_peel_n: Measured
    evidence_ref: Proof


def lock_trials(conn, substrate):
    conn.execute("SELECT pg_advisory_xact_lock(162000+%s)", (1 if substrate == "kraft" else 2,))


def enter_trial(conn, data):
    lock_trials(conn, data.substrate)
    return conn.execute(
        """
        INSERT INTO peel_trials VALUES (%(code)s,%(substrate)s,%(top_gsm)s,%(bottom_gsm)s,
                                       %(top_peel_n)s,%(bottom_peel_n)s,%(evidence_ref)s) RETURNING *
        """, data.model_dump(),
    ).fetchone()


def series(conn, substrate):
    return conn.execute(
        "SELECT * FROM peel_trials WHERE substrate=%s ORDER BY code", (substrate,)
    ).fetchall()


def digest(rows):
    return sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
