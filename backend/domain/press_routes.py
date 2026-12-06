from fastapi import APIRouter, Depends

from domain.adhesive_lots import Code
from domain.press_issues import Consumption, PressInput, balance, close_issue, reserve
from domain.qualification_window import window
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/bonding-windows", tags=["压机领料与面积台账"])


@router.get("/{code}")
def production_window(code: Code, actor=Depends(require())):
    with transaction() as conn:
        row = window(conn, code)
        row.pop("issued_by")
        return {**row, **balance(conn, row)}


@router.post("/{code}/issues", status_code=201)
def issue_request(code: Code, data: PressInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return reserve(conn, code, data)


@router.post("/{code}/issues/{ticket}/consume")
def actual_usage(code: Code, ticket: Code, data: Consumption, actor=Depends(require("reviewer"))):
    with transaction() as conn:
        return close_issue(conn, code, ticket, data)
