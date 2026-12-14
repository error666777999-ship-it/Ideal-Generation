from fastapi import APIRouter, Depends, HTTPException

from app.schemas.topics import TopicCreate, TopicRename
from app.services import topic_service
from app.services.topic_service import TopicError
from app.core.dependencies import get_current_user


router = APIRouter()


def handle_error(error):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.get("/topics/{topic_id}")
def get_database_topic(topic_id: int):
    try:
        return topic_service.get_topic(topic_id)
    except TopicError as error:
        handle_error(error)


@router.post("/topics", status_code=201)
def add_topics(topic: TopicCreate):
    try:
        return topic_service.create_topic(topic)
    except TopicError as error:
        handle_error(error)


@router.patch("/topics/{topic_id}")
def rename_topic(topic_id: int, data: TopicRename):
    try:
        return topic_service.rename_topic(topic_id, data)
    except TopicError as error:
        handle_error(error)


@router.delete("/topics/{topic_id}")
def delete_topic(
    topic_id: int,
    user=Depends(get_current_user),
):
    try:
        return topic_service.delete_topic(topic_id, user)
    except TopicError as error:
        handle_error(error)


@router.get("/topics")
def get_database_topics(
    season: str | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
    sort: str = "oldest",
):
    try:
        return topic_service.get_topics(season, q, limit, offset, sort)
    except TopicError as error:
        handle_error(error)