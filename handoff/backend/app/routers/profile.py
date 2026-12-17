from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.dependencies import get_current_user
from app.schemas.profile import ProfileUpdate
from app.services import profile_service

router = APIRouter(tags=["Profiles"])


def _raise(error: profile_service.ProfileError):
    raise HTTPException(status_code=error.status_code, detail=error.detail)


@router.put("/me/profile")
def update_my_profile(data: ProfileUpdate, user: dict = Depends(get_current_user)):
    try:
        return profile_service.update_me(user, data)
    except profile_service.ProfileError as error:
        _raise(error)


@router.get("/users/{username}/public-profile")
def get_public_profile(username: str = Path(min_length=3, max_length=32)):
    try:
        return profile_service.get_public(username)
    except profile_service.ProfileError as error:
        _raise(error)
