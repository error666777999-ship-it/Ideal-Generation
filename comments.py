from contextlib import closing
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from psycopg2.extras import RealDictCursor
from psycopg2.errors import ForeignKeyViolation
from database import get_connection

router = APIRouter()

@router.get("/topics/{topic_id}/comments")
def get_comments (topic_id:int):
    with(
        closing(get_connection()) as conn,
        conn.cursor(cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            "select 1 from topics where id = %s",
            (topic_id,),
        )
        if cur.fetchone() is None:
            raise HTTPException(status_code=404,detail="topic not found")
        cur.execute(
            """
            select id, topic_id, body 
            from comments 
            where topic_id = %s
            order by id
            """,
            (topic_id,),
        )
        return cur.fetchall()
    
class CommentCreate(BaseModel):
    body:str
@router.post("/topics/{topic_id}/comments",status_code=201)
def create_comment(topic_id:int, data:CommentCreate):
    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422, detail= "comment cannot be empty")
    try:
        with (
            closing (get_connection())as conn,
            conn.cursor(cursor_factory=RealDictCursor) as cur ,
        ):
            cur.execute(
                """
                insert into comments(topic_id , body) 
                values(%s,%s) 
                returning id, topic_id, body
                """,
                (topic_id, body),
            )
            comment = cur.fetchone()
            conn.commit()
    except ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="topic not found")
    return comment

@router.delete("/topics/{topic_id}/comments/{comment_id}")
def delete_comment(topic_id: int , comment_id :int):
    with (
        closing(get_connection()) as conn,
        conn.cursor(cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            """
            Delete from comments 
            where topic_id = %s and id = %s
            returning id, topic_id,body
            """,
            (topic_id,comment_id),
        )
        deleted_comment = cur.fetchone()
        if deleted_comment is None:
            raise HTTPException(status_code=404, detail= "comments not found")
        conn.commit()
    return deleted_comment

class CommentBody(BaseModel):
    body:str

@router.patch("/topics/{topic_id}/comments/{comment_id}")
def update_comment (topic_id: int, comment_id: int, data:CommentBody):

    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422,detail= "Comment cannot be empty")
    with (
        closing(get_connection()) as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
          ):
        cur.execute(
            """
            Update comments
            set body = %s 
            where topic_id = %s and id=%s
            returning id, topic_id,body
            """,
            (body,topic_id, comment_id),
        )
        updated_comment = cur.fetchone()
        if updated_comment is None:
            raise HTTPException(status_code=404, detail= "comment not found")
        con.commit()
    return updated_comment
