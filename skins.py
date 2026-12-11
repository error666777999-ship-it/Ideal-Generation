from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Literal

from api import get_current_user
from database import get_connection,release_connection
from psycopg2.extras import RealDictCursor

router = APIRouter()

class SkinCreate(BaseModel):
    name:Field(min_length=1,max_length=100)
    image_url: str | None = None
    model_type: Literal["classic", "slim"] = "classic"

