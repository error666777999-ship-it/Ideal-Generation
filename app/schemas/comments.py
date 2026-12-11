from typing import Literal

from pydantic import BaseModel, Field


class CommentBody(BaseModel):
    body: str = Field(min_length=1)


class CommentModeration(BaseModel):
    action: Literal["hide", "unhide"]
    reason: str = Field(min_length=1)
