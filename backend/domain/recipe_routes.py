from fastapi import APIRouter, Depends

from domain.adhesive_lots import Code
from domain.qualification_window import WindowInput, issue_window
from domain.recipe_register import RecipeInput, queue_fit, recipe, register
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/bonding-recipes", tags=["双胶配方及窗口"])


@router.post("", status_code=201)
def new_recipe(data: RecipeInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return register(conn, data)


@router.get("/{code}")
def recipe_details(code: Code, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return recipe(conn, code)


@router.post("/{code}/fit", status_code=202)
def model(code: Code, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return queue_fit(conn, code)


@router.post("/{code}/windows", status_code=201)
def approve(code: Code, data: WindowInput, actor=Depends(require("reviewer"))):
    with transaction() as conn:
        return issue_window(conn, code, data, actor)
