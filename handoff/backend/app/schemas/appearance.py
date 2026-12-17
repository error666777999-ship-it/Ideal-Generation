from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Slot = Literal["hat", "hair", "outfit", "face", "shoes", "back", "jewelry", "special"]


class BaseSkinUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_type: Literal["classic", "slim"] = "classic"
    colors: dict[str, str] = Field(default_factory=dict)

    @field_validator("colors")
    @classmethod
    def validate_colors(cls, value: dict[str, str]) -> dict[str, str]:
        allowed = {"skin", "hair", "outfit", "detail", "eyes"}
        if set(value) - allowed:
            raise ValueError("Unsupported color key")
        for color in value.values():
            if len(color) != 7 or not color.startswith("#"):
                raise ValueError("Colors must use #RRGGBB format")
            try:
                int(color[1:], 16)
            except ValueError as exc:
                raise ValueError("Colors must use #RRGGBB format") from exc
        return {k: v.lower() for k, v in value.items()}


class EquipItem(BaseModel):
    item_id: int = Field(ge=1)


class AppearanceResponse(BaseModel):
    base_skin: dict
    equipped: list[dict]
