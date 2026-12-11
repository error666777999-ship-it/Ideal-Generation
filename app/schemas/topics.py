from pydantic import BaseModel


class TopicCreate(BaseModel):
    season: str
    title: str
    description: str = ""


class TopicRename(BaseModel):
    title: str