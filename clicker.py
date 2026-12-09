from contextlib import closing
from fastapi import APIRouter, HTTPException,Depends
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field
from database import get_connection
from api import get_current_user

router = APIRouter()

@router.post("/click", status_code=200)
def click_sharon(current_user:dict = Depends(get_current_user)):
    with(
        closing (get_connection()) as conn, 
        conn.cursor(cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            """
            update users
            set pm_balance = pm_balance+1
            where id=%s
            returning pm_balance
            """,
            (current_user["id"],),
        )
        result = cur.fetchone()
        conn.commit()
        return{
            "message":"Шерон на ПМ",
            "pm_balance":result["pm_balance"]
        }