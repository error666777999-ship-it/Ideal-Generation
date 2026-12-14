from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.dependencies import get_current_user
from app.schemas.skins import SkinCreate
from app.services import skin_service
from app.services.skin_service import SkinError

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

def handle_error(error):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )

@router.patch("/skins/{skin_id}/activate")
def activate_skin(skin_id:int = Path(ge=1), current_user: dict = Depends(get_current_user)):
    try:
        return skin_service.activate_skin(skin_id,current_user)
    except SkinError as error:
        handle_error(error)