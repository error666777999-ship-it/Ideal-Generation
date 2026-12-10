from fastapi import APIRouter, Depends, HTTPException, Path
from psycopg2 import errors
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel,Field

from database import get_connection,release_connection
from api import get_current_user

router = APIRouter()

def required_admin(current_user:dict= Depends(get_current_user)):
    if current_user.get("role") != "admim":
        raise HTTPException(status_code=403,detail="required role. Only role admin")
    return current_user

class ShopItemCreate(BaseModel):
    name: str = Field(min_length=1,max_length=255)
    description: str | None = None
    price: int = Field(ge=1)
    image_url:str | None = None
class ShopItemUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    price: int = Field(default = None, ge=1)
    image_url:str | None = None

@router.get ("/items")
def get_items():
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id, name,description, price,image_url
                from shop_items
                where is_active = TRUE
                order by id
                """,
            )
            items = cur.fetchall()
        return {"items":items}
    finally:
        release_connection(conn)
        
@router.post("/items/{item_id}/purchase")
def purchase_item(item_id:int = Path(ge=1), current_user:dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select pm_balance
                from users
                where id = %s
                for update
                """,
                (current_user["id"],),
            )
            user = cur.fetchone()
            if user is None:
                raise HTTPException(status_code=404, detail="user not found")
            
            cur.execute(
                """
                select id, name, price
                from shop_items
                where id = %s and is_active = TRUE 
                for update
                """,
                (item_id,),
            )
            item = cur.fetchone()
            if item is None:
                raise HTTPException(status_code=404,detail="item not found")
            
            cur.execute(
                """
                select id
                from user_items
                where user_id = %s and item_id = %s
                """,
                (current_user["id"],item_id),
            )
            if cur.fetchone() is not None:
                raise HTTPException(status_code=409, detail="This item have in inventory")
            if user["pm_balance"] < item["price"]:
                raise HTTPException(status_code=400, detail="No money")
            
            cur.execute(
                """
                update users
                set pm_balance = pm_balance - %s
                where id = %s
                returning pm_balance
                """,
                (item["price"], current_user["id"]),
            )
            updated_user = cur.fetchone()
            
            cur.execute(
                """
                insert into user_items(user_id, item_id)
                values(%s,%s)
                """,
                (current_user["id"],item_id),
            )
        conn.commit()
        return{
            "message": "Покупка успешно совершена",
            "item":item["name"],
            "spent":item["price"],
            "pm_balance":updated_user["pm_balance"],
        }
    except errors.UniqueViolation:
        raise HTTPException(status_code=409, dateil= "This item have in your inventory")
    finally:
        release_connection(conn)
        
@router.get("/inventory")
def get_inventory(current_user: dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select 
                    shop_items.id,
                    shop_items.name,
                    shop_items.description,
                    shop_items.price,
                    shop_items.image_url,
                    user_items.purchased_at
                from user_items
                join shop_items    
                    ON shop_items.id = user_items.item_id
                where user_items.user_id = %s
                order by user_items.purchased_at Desc
                """,
                (current_user["id"],),
            )
            items = cur.fetchone()
        return{"items":items}
    finally:
        release_connection(conn)