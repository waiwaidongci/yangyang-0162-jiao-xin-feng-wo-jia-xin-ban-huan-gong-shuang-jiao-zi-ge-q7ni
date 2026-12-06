from datetime import date
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator

from domain.adhesive_lots import Code, Proof, verify_faces
from domain.peel_trials import digest, lock_trials, series
from domain.recipe_register import recipe

Area = Annotated[int, Field(ge=1, le=500000)]


class WindowInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    opens_on: date
    closes_on: date
    area_limit_m2: Area
    review_ref: Proof

    @model_validator(mode="after")
    def valid_interval(self):
        if self.closes_on < self.opens_on or (self.closes_on - self.opens_on).days > 90:
            raise ValueError("换供窗口须在 91 天以内")
        return self


def window(conn, code, *, lock=False):
    row = conn.execute(
        "SELECT * FROM bonding_windows WHERE code=%s" + (" FOR UPDATE" if lock else ""), (code,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, "换供配方窗口不存在")
    return row


def issue_window(conn, code, data, actor):
    setup = recipe(conn, code, lock=True)
    verify_faces(conn, setup, data.closes_on)
    job = conn.execute("SELECT * FROM worker_jobs WHERE id=%s", (setup["model_job_id"],)).fetchone()
    if not job or job["status"] != "completed":
        raise HTTPException(409, "尚无完成的基材剥离估计")
    lock_trials(conn, setup["substrate"])
    if job["result"]["trial_sha256"] != digest(series(conn, setup["substrate"])):
        raise HTTPException(409, "新增的剥离试片须先重新估计")
    face_coverage = job["result"]["face_estimates"]
    for face, row in face_coverage.items():
        if row["predicted_peel_n"] - row["holdout_mae_n"] < setup["min_peel_n"]:
            raise HTTPException(409, f"{face} 估算剥离裕量没有覆盖最低要求")
    return conn.execute(
        """
        INSERT INTO bonding_windows(code,recipe_code,model_job_id,opens_on,closes_on,area_limit_m2,review_ref,issued_by)
        VALUES (%(code)s,%(recipe)s,%(job)s,%(opens_on)s,%(closes_on)s,%(area_limit_m2)s,%(review_ref)s,%(actor)s)
        RETURNING *
        """, {**data.model_dump(), "recipe": code, "job": job["id"], "actor": actor["id"]},
    ).fetchone()
