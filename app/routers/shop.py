from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.dependencies import get_current_user
from app.schemas.shop import (
    ShopItemCreate,
    ShopItemUpdate,
    ShopItemStatus,
)
from app.services import shop_service
from app.services.shop_service import ShopError


router = APIRouter()


def handle_error(error):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.get("/items")
def get_items():
    return shop_service.get_items()


@router.post("/items/{item_id}/purchase")
def purchase_item(
    item_id: int = Path(ge=1),
    current_user: dict = Depends(get_current_user),
):
    try:
        return shop_service.purchase_item(item_id, current_user)
    except ShopError as error:
        handle_error(error)


@router.get("/inventory")
def get_inventory(
    current_user: dict = Depends(get_current_user),
):
    return shop_service.get_inventory(current_user)


@router.post("/items")
def create_item(
    item: ShopItemCreate,
    current_user: dict = Depends(get_current_user),
):
    try:
        return shop_service.create_item(item, current_user)
    except ShopError as error:
        handle_error(error)


@router.patch("/items/{item_id}")
def update_item(
    item: ShopItemUpdate,
    item_id: int,
    current_user: dict = Depends(get_current_user),
):
    try:
        return shop_service.update_item(item_id, item, current_user)
    except ShopError as error:
        handle_error(error)


@router.patch("/items/{item_id}/status")
def change_item_status(
    item_id: int,
    status: ShopItemStatus,
    current_user: dict = Depends(get_current_user),
):
    try:
        return shop_service.change_item_status(
            item_id,
            status,
            current_user,
        )
    except ShopError as error:
        handle_error(error)