from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.services import clicker_service

router = APIRouter(prefix="/clicker", tags=["Clicker"])


def _handle(error: clicker_service.ClickerError):
    raise HTTPException(status_code=error.status_code, detail=error.detail)


@router.get("/state")
def get_clicker_state(user: dict = Depends(get_current_user)):
    try:
        return clicker_service.state(user)
    except clicker_service.ClickerError as error:
        _handle(error)


@router.post("/click")
def click_sharon(user: dict = Depends(get_current_user)):
    try:
        return clicker_service.click(user)
    except clicker_service.ClickerError as error:
        _handle(error)
