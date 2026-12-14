from fastapi import APIRouter, Depends, HTTPException

from app.schemas.polls import PollCreate, VoteCreate
from app.services import poll_service
from app.services.poll_service import PollError
from app.core.dependencies import get_current_user


router = APIRouter()


def handle_poll_error(error: PollError):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.post("/posts/{post_id}/poll", status_code=201)
def create_poll(
    post_id: int,
    data: PollCreate,
    user: dict = Depends(get_current_user),
):
    try:
        return poll_service.create_poll(
            post_id,
            data,
            user,
        )
    except PollError as error:
        handle_poll_error(error)


@router.post("/polls/{poll_id}/vote")
def vote_poll(
    poll_id: int,
    data: VoteCreate,
    user: dict = Depends(get_current_user),
):
    try:
        return poll_service.vote_poll(
            poll_id,
            data,
            user,
        )
    except PollError as error:
        handle_poll_error(error)


@router.get("/polls/{poll_id}/results")
def get_poll_results(
    poll_id: int,
    user: dict = Depends(get_current_user),
):
    try:
        return poll_service.get_poll_results(poll_id)
    except PollError as error:
        handle_poll_error(error)
