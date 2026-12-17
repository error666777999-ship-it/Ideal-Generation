from pydantic import BaseModel, ConfigDict, Field


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    avatar_id: str = Field(pattern=r"^avatar-\d{2,}$")
    bio: str | None = Field(default=None, max_length=500)


class PublicProfileResponse(BaseModel):
    username: str
    bio: str
    role: str
    avatar_id: str
    public_stats: dict
    base_skin: dict
    equipped: list[dict]
