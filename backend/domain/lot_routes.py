from fastapi import APIRouter, Depends

from domain.adhesive_lots import Code, LotInput, Permission, add_lot, authorize_face, permissions, select_lot
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/adhesives", tags=["胶批面别资格"])


@router.post("", status_code=201)
def register(data: LotInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return add_lot(conn, data)


@router.get("/{code}")
def lot(code: Code, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return {**select_lot(conn, code), "allowed_faces": permissions(conn, code)}


@router.post("/{code}/faces", status_code=201)
def review_face(code: Code, data: Permission, actor=Depends(require("reviewer"))):
    with transaction() as conn:
        return authorize_face(conn, code, data)
