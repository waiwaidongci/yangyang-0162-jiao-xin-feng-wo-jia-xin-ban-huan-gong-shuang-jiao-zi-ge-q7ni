from fastapi import APIRouter, Depends

from domain.adhesive_lots import Substrate
from domain.peel_trials import TrialInput, enter_trial, series
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/trials", tags=["夹芯板剥离试片"])


@router.post("", status_code=201)
def add(data: TrialInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return enter_trial(conn, data)


@router.get("/{substrate}")
def history(substrate: Substrate, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return series(conn, substrate)
