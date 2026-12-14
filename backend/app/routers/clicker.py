from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.services import clicker_service


router = APIRouter()


@router.post("/click", status_code=200)
def click_sharon(
    current_user: dict = Depends(get_current_user),
):
    try:
        return clicker_service.click_sharon(current_user)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))