from typing import Annotated
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from domain.adhesive_lots import Code, Substrate, select_lot
from domain.peel_model import fit
from domain.peel_trials import Gsm, Measured, digest, lock_trials, series
from foundation.jobs import enqueue


class RecipeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    substrate: Substrate
    top_lot: Code
    bottom_lot: Code
    top_gsm: Gsm
    bottom_gsm: Gsm
    min_peel_n: Measured

    @model_validator(mode="after")
    def distinct_lots(self):
        if self.top_lot == self.bottom_lot:
            raise ValueError("换供对照需要两批可独立追溯的胶")
        return self


def recipe(conn, code, *, lock=False):
    row = conn.execute(
        "SELECT * FROM bonding_recipes WHERE code=%s" + (" FOR UPDATE" if lock else ""), (code,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "未登记该双面配方")
    return row


def register(conn, data):
    select_lot(conn, data.top_lot)
    select_lot(conn, data.bottom_lot)
    return conn.execute(
        """
        INSERT INTO bonding_recipes(code,substrate,top_lot,bottom_lot,top_gsm,bottom_gsm,min_peel_n)
        VALUES (%(code)s,%(substrate)s,%(top_lot)s,%(bottom_lot)s,%(top_gsm)s,%(bottom_gsm)s,%(min_peel_n)s)
        RETURNING *
        """, data.model_dump(),
    ).fetchone()


def queue_fit(conn, code):
    row = recipe(conn, code, lock=True)
    prior = row["model_job_id"]
    if prior and conn.execute("SELECT status FROM worker_jobs WHERE id=%s", (prior,)).fetchone()["status"] == "queued":
        return {"job_id": str(prior), "recipe_code": code}
    job = enqueue(conn, "estimate_face_peel", {"code": code})
    conn.execute("UPDATE bonding_recipes SET model_job_id=%s WHERE code=%s", (job, code))
    return {"job_id": job, "recipe_code": code}


def estimate(conn, payload):
    row = recipe(conn, payload["code"], lock=True)
    lock_trials(conn, row["substrate"])
    trials = series(conn, row["substrate"])
    return {"recipe_code": row["code"], "algorithm": "nonnegative least squares", "trials": len(trials),
            "trial_sha256": digest(trials), "face_estimates": fit(trials, row)}
