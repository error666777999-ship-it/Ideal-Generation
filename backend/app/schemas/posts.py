from typing import Literal

from pydantic import BaseModel, Field


class PostCreate(BaseModel):
    topic_id: int = Field(gt=0)
    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    image_url: str | None = None
    video_url: str | None = None
    is_spoiler: bool = False


class PostTitleUpdate(BaseModel):
    title: str = Field(min_length=1)


class PostReaction(BaseModel):
    reaction: Literal[-1, 1] = Field(
        description="1 for like, -1 for dislike"
    )


class PostModeration(BaseModel):
    action: Literal["hide", "unhide"]
    reason: str = Field(min_length=1)
