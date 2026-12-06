from datetime import date
from typing import Annotated

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from domain.adhesive_lots import Code, Proof
from domain.qualification_window import Area, window


class PressInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    press_order: Proof
    work_day: date
    allocated_m2: Area


class Consumption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    consumed_m2: Annotated[int, Field(ge=0, le=500000)]
    issue_ref: Proof


def balance(conn, row):
    totals = conn.execute(
        """
        SELECT COALESCE(sum(allocated_m2) FILTER (WHERE closed_at IS NULL),0) AS reserved_m2,
               COALESCE(sum(consumed_m2),0) AS consumed_m2 FROM panel_issues WHERE window_code=%s
        """, (row["code"],),
    ).fetchone()
    return {**totals, "remaining_m2": row["area_limit_m2"] - sum(totals.values())}


def reserve(conn, code, data):
    row = window(conn, code, lock=True)
    if not row["opens_on"] <= data.work_day <= row["closes_on"]:
        raise HTTPException(409, "压机工单不在资格生产窗口内")
    if data.allocated_m2 > balance(conn, row)["remaining_m2"]:
        raise HTTPException(409, "该换供窗口的剩余面积不足")
    issue = conn.execute(
        """
        INSERT INTO panel_issues(code,window_code,press_order,work_day,allocated_m2)
        VALUES (%(code)s,%(window)s,%(press_order)s,%(work_day)s,%(allocated_m2)s) RETURNING *
        """, {**data.model_dump(), "window": code},
    ).fetchone()
    return {"issue": issue, **balance(conn, row)}


def close_issue(conn, code, issue_code, data):
    row = window(conn, code, lock=True)
    issued = conn.execute(
        "SELECT * FROM panel_issues WHERE code=%s AND window_code=%s", (issue_code, code)
    ).fetchone()
    if issued is None:
        raise HTTPException(404, "工单不属于该窗口")
    if issued["closed_at"] is not None:
        if issued["consumed_m2"] == data.consumed_m2 and issued["issue_ref"] == data.issue_ref:
            return {"issue": issued, **balance(conn, row)}
        raise HTTPException(409, "完工面积凭据已经固化")
    if data.consumed_m2 > issued["allocated_m2"]:
        raise HTTPException(409, "实际耗用不能超过原工单预留面积")
    saved = conn.execute(
        """
        UPDATE panel_issues SET consumed_m2=%s,issue_ref=%s,closed_at=now() WHERE code=%s RETURNING *
        """, (data.consumed_m2, data.issue_ref, issue_code),
    ).fetchone()
    return {"issue": saved, **balance(conn, row)}
