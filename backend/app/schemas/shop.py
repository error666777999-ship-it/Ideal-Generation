from pydantic import BaseModel, Field


class ShopItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    price: int = Field(ge=1)
    image_url: str | None = None


class ShopItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    price: int | None = Field(default=None, ge=1)
    image_url: str | None = None


class ShopItemStatus(BaseModel):
    is_active: bool