from pydantic import BaseModel, Field


class PollCreate(BaseModel):
    allow_multiple: bool = False
    allow_change: bool = True
    options: list[str] = Field(min_length=2, max_length=10)


class VoteCreate(BaseModel):
    option_ids: list[int] = Field(min_length=1, max_length=10)
