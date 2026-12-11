from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Literal

from app.routers.auth import get_current_user
from app.db.database import get_connection,release_connection
from psycopg2.extras import RealDictCursor

router = APIRouter()

class SkinCreate(BaseModel):
    name:str = Field(min_length=1,max_length=100)
    image_url: str | None = None
    model_type: Literal["classic", "slim"] = "classic"

@router.post("/skins")
def craete_skin(
    skin:SkinCreate,
    current_user:dict = Depends(get_current_user)
):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                insert into user_skins(
                    user_id,
                    name,
                    image_url,
                    model_type
                )
                values(%s,%s,%s,%s)
                returning id,user_id, name, image_url, model_type, is_active, created_at
                """,
                (
                    current_user["id"],
                    skin.name,
                    skin.image_url,
                    skin.model_type
                )
            )
            new_skin = cur.fetchone()
        conn.commit()
        return {"message":"skin created", "skin":new_skin}
    finally:
        release_connection(conn)
        
@router.get("/skins")
def get_skins(current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id, name, image_url, model_type,
                    is_active, created_at
                from user_skins
                where user_id = %s
                order by created_at desc
                """,
                (current_user["id"],),
            )
            
            skins = cur.fetchall()
        return{"skins":skins}
    finally:
        release_connection(conn)
        
