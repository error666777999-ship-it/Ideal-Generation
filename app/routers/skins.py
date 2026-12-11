from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.schemas.skins import SkinCreate
from app.services import skin_service


router = APIRouter()


@router.post("/skins")
def create_skin(
    skin: SkinCreate,
    current_user: dict = Depends(get_current_user),
):
    result = skin_service.create_skin(skin, current_user)

    return {
        "message": "skin created",
        "skin": result,
    }


@router.get("/skins")
def get_skins(
    current_user: dict = Depends(get_current_user),
):
    return skin_service.get_skins(current_user)