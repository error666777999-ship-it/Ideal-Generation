from fastapi import APIRouter, HTTPException,Depends
from pydantic import BaseModel
from psycopg2.extras import RealDictCursor
from psycopg2.errors import ForeignKeyViolation
from app.db.database import get_connection,release_connection
from app.routers.auth import get_current_user
from typing import Literal

router = APIRouter()
class CommentCreate(BaseModel):
    body:str
class CommentBody(BaseModel):
    body:str    
class CommentUpdate(BaseModel):
    body:str  
class PostCommentCreate(BaseModel):
    body:str
class CommentModeration(BaseModel):
    action: Literal ["hide","unhide"]
    reason: str
    
@router.get("/topics/{topic_id}/comments")
def get_comments (topic_id:int):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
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
            comments = cur.fetchall()
        return comments
    finally:
        release_connection(conn)
    
@router.post("/topics/{topic_id}/comments",status_code=201)
def create_comment(topic_id:int, data:CommentCreate):
    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422, detail= "comment cannot be empty")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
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
        return comment
    except ForeignKeyViolation:
        raise HTTPException(status_code=404, detail="topic not found")
    finally:
        release_connection(conn)

@router.delete("/topics/{topic_id}/comments/{comment_id}")
def delete_comment(topic_id: int , comment_id :int):
    
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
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
    finally:
        release_connection(conn)



@router.patch("/topics/{topic_id}/comments/{comment_id}")
def update_comment (topic_id: int, comment_id: int, data:CommentBody):

    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422,detail= "Comment cannot be empty")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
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
        conn.commit()
        return updated_comment
    finally:
        release_connection(conn)

@router.get("/posts/{post_id}/comments")
def get_post_comments (post_id : int, limit: int = 20 , offset : int = 0, sort : str = "oldest"):
    if not 1<= limit<= 100 or offset < 0:
        raise HTTPException(status_code=422 , detail="Limit must be between 1 and 100. offset must be 0 or greater")
    if sort not in ("oldest","newest"):
        raise HTTPException (status_code=422, detail="sort must be oldest or newest")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "select 1 from posts where id = %s", (post_id,),
            )
            if cur.fetchone() is None:
                raise HTTPException(status_code=404, detail="post not found")
            order = "ASC" if sort == "oldest" else "DESC"
            cur.execute(
                f"""
                select post_comments.id, post_comments.post_id, user_id,users.username as author, body, created_at
                from post_comments
                join users on users.id = post_comments.user_id
                where post_comments.post_id = %s
                AND post_comments.is_hidden = FALSE
                order by created_at {order} , id {order}
                limit %s offset %s
                """,
                (post_id,limit, offset),
            )
            post_comments = cur.fetchall()
        return post_comments 
    finally:
        release_connection(conn)

@router.post("/posts/{post_id}/comments")
def add_post_comment(post_id:int, data:PostCommentCreate, user=Depends(get_current_user)):
    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422,detail="Comment cannot be empty")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                insert into post_comments(post_id,user_id, body)
                values(%s,%s,%s)
                returning id, post_id, user_id, body, created_at
                """,
                (post_id, user["id"],body),
            )
            post_comment=cur.fetchone()
        conn.commit()
        return post_comment
            
    except ForeignKeyViolation:
        raise HTTPException(status_code=404,detail="post not found")
    finally:
        release_connection(conn)

@router.delete("/posts/{post_id}/comments/{comment_id}")
def delete_post_comment(post_id:int,comment_id:int,user=Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "select user_id from post_comments where id=%s and post_id= %s", (comment_id,post_id),
            )
            comment = cur.fetchone()
            
            if comment is None:
                raise HTTPException (status_code=404, detail= "comment not found")
            
            if (
                user["role"] not in ("moderator","admin")
                and comment["user_id"] != user["id"]
            ):
                raise HTTPException(status_code=403, detail="You cannot delete this comment")
            
            
            cur.execute(
                """
                delete from post_comments
                where id =%s and post_id = %s
                returning id, post_id, user_id, body, created_at
                """,
                (comment_id,post_id),
            )
            deleted_post_comment = cur.fetchone()
        conn.commit()
        return deleted_post_comment
    finally:
        release_connection(conn)
    
@router.patch("/posts/{post_id}/comments/{comment_id}")
def update_post_comment (post_id:int,comment_id:int,data:CommentUpdate,user=Depends(get_current_user)):
    body = data.body.strip()
    if not body:
        raise HTTPException(status_code=422,detail= "Comment cannot be empty")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select user_id from post_comments where id =%s and post_id =%s
                """,
                (comment_id,post_id),
            )
            post= cur.fetchone()
            if post is None:
                raise HTTPException (status_code=404, detail= "comment not found")
            if (
                user["role"] not in ("moderator", "admin")
                and post["user_id"] !=user["id"]
            ):
                raise HTTPException(status_code=403, detail="You cannot edit this comment")
            cur.execute(
                """
                update post_comments
                set body = %s
                where id= %s and post_id = %s 
                returning id, post_id, user_id, body, created_at
                """,
                (body,comment_id,post_id),
            )
            updated_post_comment=cur.fetchone()
            if updated_post_comment is None:
                raise HTTPException(status_code=404, detail="comment not found")
        conn.commit()
        return updated_post_comment
    finally:
        release_connection(conn)
    
@router.patch("/posts/{post_id}/comments/{comment_id}/moderation")
def moderate_comment(
        post_id:int,
        comment_id:int,
        data:CommentModeration,
        user=Depends(get_current_user),
    ):
    if user["role"] not in ("moderator","admin"):
        raise HTTPException(status_code=403,detail="only moderator can do this")
    reason = data.reason.strip()
    if not reason:
        raise HTTPException (status_code=422,detail="reason is required")
    is_hidden = data.action == "hide"
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory= RealDictCursor) as cur:
            cur.execute(
                """
                update post_comments
                set is_hidden = %s
                where id = %s and post_id = %s
                returning id,post_id , is_hidden
                """,
                (is_hidden,comment_id,post_id),
            )
            comment= cur.fetchone()
            
            if comment is None:
                raise HTTPException(status_code=404, detail="comment not found")
            cur.execute(
                """
                insert into moderation_logs
                (moderator_id , target_type, target_id, action,reason)
                values (%s,%s,%s,%s,%s)
                """,
                (user["id"],"comment",comment_id,data.action,reason),
            )
        conn.commit()
        return{
            "message": "Moderator action completed",
            "comment":comment,
            "action": data.action,
            "reason":reason,
        }
    finally:
        release_connection(conn)