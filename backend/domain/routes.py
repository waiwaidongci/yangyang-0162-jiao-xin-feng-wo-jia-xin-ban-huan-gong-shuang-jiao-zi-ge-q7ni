from fastapi import APIRouter

from domain.lot_routes import router as lots
from domain.press_routes import router as press
from domain.recipe_routes import router as recipes
from domain.trial_routes import router as trials

router = APIRouter()
for child in (lots, press, recipes, trials):
    router.include_router(child)
