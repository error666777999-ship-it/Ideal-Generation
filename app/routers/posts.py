from fastapi import APIRouter, Depends, HTTPException

from app.schemas.posts import (
    PostCreate,
    PostTitleUpdate,
    PostReaction,
    PostModeration,
)
from app.services import post_service
from app.services.post_service import PostError
from app.core.dependencies import get_current_user


router = APIRouter()


def handle_post_error(error: PostError):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.get("/posts")
def get_posts(
    season: str | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
    sort: str = "oldest",
):
    try:
        return post_service.get_posts(
            season,
            q,
            limit,
            offset,
            sort,
        )
    except PostError as error:
        handle_post_error(error)


@router.post("/posts", status_code=201)
def create_post(
    data: PostCreate,
    user: dict = Depends(get_current_user),
):
    try:
        return post_service.create_post(data, user)
    except PostError as error:
        handle_post_error(error)


@router.get("/posts/{post_id}")
def get_post(post_id: int):
    try:
        return post_service.get_post(post_id)
    except PostError as error:
        handle_post_error(error)


@router.patch("/posts/{post_id}")
def update_post(
    post_id: int,
    data: PostTitleUpdate,
    user: dict = Depends(get_current_user),
):
    try:
        return post_service.update_post(post_id, data, user)
    except PostError as error:
        handle_post_error(error)


@router.delete("/posts/{post_id}")
def delete_post(
    post_id: int,
    user: dict = Depends(get_current_user),
):
    try:
        return post_service.delete_post(post_id, user)
    except PostError as error:
        handle_post_error(error)


@router.put("/posts/{post_id}/reaction")
def save_reaction(
    post_id: int,
    data: PostReaction,
    user: dict = Depends(get_current_user),
):
    try:
        return post_service.save_reaction(
            post_id,
            data.reaction,
            user,
        )
    except PostError as error:
        handle_post_error(error)


@router.get("/posts/{post_id}/reaction")
def get_reactions(post_id: int):
    try:
        return post_service.get_reactions(post_id)
    except PostError as error:
        handle_post_error(error)


@router.patch("/posts/{post_id}/moderation")
def moderate_post(
    post_id: int,
    data: PostModeration,
    user: dict = Depends(get_current_user),
):
    try:
        return post_service.moderate_post(post_id, data, user)
    except PostError as error:
        handle_post_error(error)
