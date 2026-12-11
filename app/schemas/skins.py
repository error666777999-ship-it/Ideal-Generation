from pydantic import BaseModel, Field
from typing import Literal


class SkinCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    image_url: str | None = None
    model_type: Literal["classic", "slim"] = "classic"