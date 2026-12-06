from datetime import date
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, StringConstraints

Code = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9-]{3,40}$")]
Proof = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=100)]
Substrate = Literal["kraft", "aluminium"]
Face = Literal["top", "bottom"]


class LotInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Code
    supplier: Proof
    lot_sheet: Proof


class Permission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    substrate: Substrate
    face: Face
    expires_on: date
    approval_ref: Proof


def select_lot(conn, code):
    row = conn.execute("SELECT * FROM adhesive_lots WHERE code=%s", (code,)).fetchone()
    if row is None:
        raise HTTPException(404, "未登记该供方批次")
    return row


def add_lot(conn, data):
    return conn.execute(
        "INSERT INTO adhesive_lots VALUES (%s,%s,%s) RETURNING *", (data.code, data.supplier, data.lot_sheet)
    ).fetchone()


def permissions(conn, lot):
    return conn.execute(
        "SELECT * FROM permitted_faces WHERE lot_code=%s ORDER BY substrate,face", (lot,)
    ).fetchall()


def authorize_face(conn, lot, data):
    select_lot(conn, lot)
    return conn.execute(
        "INSERT INTO permitted_faces VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (lot, data.substrate, data.face, data.expires_on, data.approval_ref),
    ).fetchone()


def verify_faces(conn, recipe, through):
    for face in ("top", "bottom"):
        row = conn.execute(
            """
            SELECT expires_on FROM permitted_faces WHERE lot_code=%s AND substrate=%s AND face=%s
            """, (recipe[f"{face}_lot"], recipe["substrate"], face),
        ).fetchone()
        if row is None:
            raise HTTPException(409, f"{face} 批次没有此基材的面别资格")
        if row["expires_on"] < through:
            raise HTTPException(409, f"{face} 面别资格无法覆盖窗口结束日")
