import base64
import binascii
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


Slot = Literal["hat", "hair", "outfit", "face", "shoes", "back", "jewelry", "special"]


class BaseSkinUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    model_type: Literal["classic", "slim"] = "classic"
    colors: dict[str, str] = Field(default_factory=dict)
    skin_texture_base64: str | None = Field(default=None, max_length=120_000)
    clear_skin_texture: bool = False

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

    @field_validator("skin_texture_base64")
    @classmethod
    def validate_skin_texture(cls, value: str | None) -> str | None:
        if value is None:
            return value
        try:
            raw = base64.b64decode(value, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError("Skin texture must be base64 PNG") from exc
        if len(raw) > 90_000 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Skin texture must be a PNG up to 90 KB")
        if len(raw) < 24 or raw[12:16] != b"IHDR":
            raise ValueError("Invalid PNG header")
        width = int.from_bytes(raw[16:20], "big")
        height = int.from_bytes(raw[20:24], "big")
        if (width, height) != (64, 64):
            raise ValueError("Skin texture must be 64x64")
        return value


class AppearanceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_skin: BaseSkinUpdate


class EquipItem(BaseModel):
    item_id: int = Field(ge=1)


class AppearanceResponse(BaseModel):
    base_skin: dict
    equipped: list[dict]
