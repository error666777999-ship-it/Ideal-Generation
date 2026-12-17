from typing import Literal

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.schemas.appearance import AppearanceUpdate, EquipItem
from app.services import appearance_service

router = APIRouter(prefix="/appearance", tags=["Appearance"])
Slot = Literal["hat", "hair", "outfit", "face", "shoes", "back", "jewelry", "special"]


def _raise(error: appearance_service.AppearanceError):
    raise HTTPException(status_code=error.status_code, detail=error.detail)


@router.get("/me")
def get_my_appearance(user: dict = Depends(get_current_user)):
    return appearance_service.get_me(user)


@router.put("/me")
def update_my_base_skin(data: AppearanceUpdate, user: dict = Depends(get_current_user)):
    return {"base_skin": appearance_service.update_base(user, data.base_skin)}


@router.put("/me/equipment/{slot}")
def equip_item(slot: Slot, data: EquipItem, user: dict = Depends(get_current_user)):
    try:
        return {"item": appearance_service.equip_item(user, slot, data.item_id)}
    except appearance_service.AppearanceError as error:
        _raise(error)


@router.delete("/me/equipment/{slot}")
def remove_item(slot: Slot, user: dict = Depends(get_current_user)):
    try:
        return appearance_service.remove_item(user, slot)
    except appearance_service.AppearanceError as error:
        _raise(error)
