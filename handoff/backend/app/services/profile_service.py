import json
from pathlib import Path

from app.repositories import profile_repository
from app.repositories.appearance_repository import get_appearance


class ProfileError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


def _avatar_ids() -> set[str]:
    manifest = Path(__file__).resolve().parents[1] / "data" / "avatars.json"
    try:
        return {entry["id"] for entry in json.loads(manifest.read_text(encoding="utf-8"))}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ProfileError(503, "Avatar library is unavailable") from exc


def update_me(user: dict, data) -> dict:
    if data.avatar_id not in _avatar_ids():
        raise ProfileError(422, "Unknown avatar")
    updated = profile_repository.update_profile(user["id"], data.avatar_id, data.bio)
    if updated is None:
        raise ProfileError(404, "User not found")
    return updated


def get_public(username: str) -> dict:
    profile = profile_repository.public_profile(username)
    if profile is None:
        raise ProfileError(404, "Profile not found")
    appearance = get_appearance_by_username(profile["username"])
    profile.update(appearance)
    return profile


def get_appearance_by_username(username: str) -> dict:
    # Resolve the internal id with a second privacy-limited lookup; no credentials are selected.
    user_id = profile_repository.user_id_by_username(username)
    if user_id is None:
        raise ProfileError(404, "Profile not found")
    return get_appearance(user_id)
