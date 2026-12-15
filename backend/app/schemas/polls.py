from datetime import datetime
from pydantic import BaseModel, Field


class PollCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    question: str = Field(min_length=5, max_length=1000)

    options: list[str] = Field(min_length=2, max_length=10)

    allow_multiple: bool = False
    allow_change: bool = True
    expires_at: datetime | None = None


class VoteCreate(BaseModel):
    option_ids: list[int] = Field(min_length=1, max_length=10)
