from fastapi import APIRouter, Depends, HTTPException

from app.schemas.comments import CommentBody, CommentModeration
from app.services import comments_service
from app.services.comments_service import CommentError
from app.core.dependencies import get_current_user


router = APIRouter()


def handle_comment_error(error: CommentError):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


# Обычные комментарии к темам

@router.get("/topics/{topic_id}/comments")
def get_comments(topic_id: int):
    try:
        return comments_service.get_topic_comments(topic_id)
    except CommentError as error:
        handle_comment_error(error)


@router.post("/topics/{topic_id}/comments", status_code=201)
def create_comment(topic_id: int, data: CommentBody):
    try:
        return comments_service.create_topic_comment(
            topic_id,
            data.body,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.delete("/topics/{topic_id}/comments/{comment_id}")
def delete_comment(topic_id: int, comment_id: int):
    try:
        return comments_service.delete_topic_comment(
            topic_id,
            comment_id,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.patch("/topics/{topic_id}/comments/{comment_id}")
def update_comment(
    topic_id: int,
    comment_id: int,
    data: CommentBody,
):
    try:
        return comments_service.update_topic_comment(
            topic_id,
            comment_id,
            data.body,
        )
    except CommentError as error:
        handle_comment_error(error)


# Комментарии к публикациям

@router.get("/posts/{post_id}/comments")
def get_post_comments(
    post_id: int,
    limit: int = 20,
    offset: int = 0,
    sort: str = "oldest",
):
    try:
        return comments_service.get_post_comments(
            post_id,
            limit,
            offset,
            sort,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.post("/posts/{post_id}/comments", status_code=201)
def add_post_comment(
    post_id: int,
    data: CommentBody,
    user: dict = Depends(get_current_user),
):
    try:
        return comments_service.create_post_comment(
            post_id,
            data.body,
            user,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.delete("/posts/{post_id}/comments/{comment_id}")
def delete_post_comment(
    post_id: int,
    comment_id: int,
    user: dict = Depends(get_current_user),
):
    try:
        return comments_service.delete_post_comment(
            post_id,
            comment_id,
            user,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.patch("/posts/{post_id}/comments/{comment_id}")
def update_post_comment(
    post_id: int,
    comment_id: int,
    data: CommentBody,
    user: dict = Depends(get_current_user),
):
    try:
        return comments_service.update_post_comment(
            post_id,
            comment_id,
            data.body,
            user,
        )
    except CommentError as error:
        handle_comment_error(error)


@router.patch("/posts/{post_id}/comments/{comment_id}/moderation")
def moderate_comment(
    post_id: int,
    comment_id: int,
    data: CommentModeration,
    user: dict = Depends(get_current_user),
):
    try:
        return comments_service.moderate_post_comment(
            post_id,
            comment_id,
            data,
            user,
        )
    except CommentError as error:
        handle_comment_error(error)
