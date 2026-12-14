from pydantic import BaseModel, Field, field_validator


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=15)
    password: str = Field(min_length=8, max_length=993)

    @field_validator("username", mode="before")
    @classmethod
    def strip_username(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class ProfileUpdate(BaseModel):
    bio: str = Field(max_length=300)


class UserLogin(BaseModel):
    username: str
    password: str
    
class RefreshRequest(BaseModel):
    refresh_token:str