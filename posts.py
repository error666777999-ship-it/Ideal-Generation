from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from contextlib import contextmanager
from psycopg2.extras import RealDictCursor
from database import get_connection
from api import get_current_user
from typing import Literal

router = APIRouter()

@contextmanager
def get_db_connection():
    con = get_connection()
    try:
        yield con
    finally:
        if con.closed ==0:
            con.rollback()
            con.close()

class PostModeration(BaseModel):
    action: Literal ["hide", "unhide"]
    reason: str

class PostCreate(BaseModel):
    topic_id: int
    title: str
    body: str
    image_url: str |None = None
    video_url : str | None = None 
    is_spoiler : bool = False
    
class PostReaction(BaseModel):
    reaction:Literal[-1,1] = Field(description="1 for like, -1 for dislike")
    
@router.get("/posts")
def get_posts(season : str | None = None, q:str |None = None, limit:int =20, offset:int=0, sort:str="oldest"):
    
    if sort not in ("oldest","newest"):
        raise HTTPException (status_code=422, detail="sort must be oldest or newest")
    
    if not 1<= limit <= 100 or offset <0:
        raise HTTPException(status_code=422 , detail="Limit must be between 1 and 100. offset must be 0 or greater")
    
    
    with (
        get_db_connection() as con,
        con.cursor (cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            """
            SELECT posts.id, posts.title, posts.body, posts.image_url, posts.video_url, 
            posts.is_spoiler, posts.created_at, users.username as author, 
            topics.title as topic, topics.season,
            (SELECT count(*) FROM post_reactions
            WHERE post_id = posts.id AND reaction = 1) AS likes,
            (SELECT count(*) FROM post_reactions
            WHERE post_id = posts.id AND reaction = -1) AS dislikes,
            (select count(*) from post_comments
            where post_id = posts.id)as comments_count
            from posts
            join users on users.id = posts.author_id
            join topics on topics.id = posts.topic_id
            Where posts.is_hidden = FALSE
            and (%s::text is null or topics.season =%s) 
            and (%s::text is null or posts.title ILIKE %s)
            order by posts.id DESc
            """,
            (season , season , q, f"%{q}%" if q is not None else None),
        )

        posts=cur.fetchall()
    if sort == "oldest":
        posts.reverse()
        
    return posts[offset: offset + limit]
    
@router.post("/posts", status_code=201)
def create_post(data:PostCreate, user= Depends(get_current_user)):
    title = data.title.strip()
    body = data.body.strip()
    
    if not title or not body:
        raise HTTPException(status_code=422, detail="title or body are required")
    
    with (
        get_db_connection() as con,
        con.cursor (cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            "Select 1 from topics where id = %s",
            (data.topic_id,),
        )
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="Topic not found")
        cur.execute(
            """
            insert into posts (author_id,topic_id,title, body, image_url,video_url, is_spoiler)
            values (%s,%s,%s,%s,%s,%s,%s)
            returning id, author_id,topic_id,title, body, image_url,video_url, is_spoiler,created_at
            """,
            (
                user["id"],
                data.topic_id,
                title,
                body,
                data.image_url,
                data.video_url,
                data.is_spoiler,
            ),
        )
        created_post = cur.fetchone()
        con.commit()
        return created_post
 
@router.get("/posts/{post_id}")
def get_post(post_id:int):
    with (
        get_db_connection() as con,
        con.cursor(cursor_factory = RealDictCursor) as cur,
        ):
        cur.execute(
            """
            SELECT posts.id, posts.title, posts.body, posts.image_url, posts.video_url, posts.is_spoiler, posts.created_at, users.username as author, topics.title as topic, topics.season
            from posts
            join users on users.id = posts.author_id
            join topics on topics.id = posts.topic_id
            where posts.id = %s
            and posts.is_hidden = FALSE
            """,
            (post_id,),
        )
        geted_post = cur.fetchone()
        if geted_post is None:
            raise HTTPException (status_code=404 , detail= "Post not found")
        return geted_post
    
class PostTitleUppdate(BaseModel):
    title:str
    
@router.patch("/posts/{post_id}")
def update_post(post_id: int,data: PostTitleUppdate, user= Depends(get_current_user)):
    title = data.title.strip()
    if not title:
        raise HTTPException (status_code=422, detail="Title are required")
    with(
        get_db_connection() as con,
        con.cursor (cursor_factory=RealDictCursor) as cur,
    ): 
        cur.execute(
            "select author_id from posts where id = %s",(post_id,),
        )
        post = cur.fetchone()
        if post is None :
            raise HTTPException (status_code=404, detail= "Post not found")
        if post["author_id"] != user["id"]:
            raise HTTPException (status_code=403, detail="Anathor post not be edit.")
        
        cur.execute(
            "Update posts set title=%s where id = %s returning id, title,author_id",(title, post_id),
        )
        updated_post = cur.fetchone()
        con.commit()
        return updated_post
    
@router.delete("/posts/{post_id}")
def delete_post (post_id : int, user = Depends(get_current_user)):
    with (
        get_db_connection() as con,
        con.cursor(cursor_factory= RealDictCursor) as cur,
    ): 
       
        cur.execute(
            "select author_id from posts where id = %s",(post_id,),
        )

        post = cur.fetchone()
        if (
            user["role"] not in ("moderator","admin")
            and post["author_id"] != user["id"]
        ):
            raise HTTPException( status_code=403, detail="You cannot delete this post" )
        
        
        if post is None :
            raise HTTPException (status_code=404, detail= "Post not found")
        
        cur.execute(
            "delete from posts where id =%s returning id, title, author_id", (post_id,),
        )
        deleted_post= cur.fetchone()
        con.commit()
        return deleted_post
    
@router.put("/posts/{post_id}/reaction")
def save_reaction(post_id:int, data:PostReaction, user=Depends(get_current_user)):
    reaction = data.reaction
    with (
        get_db_connection() as con,
        con.cursor (cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            "select 1 from posts where id = %s", (post_id,),
        )
        posts= cur.fetchone()
        if posts is None:
            raise HTTPException(status_code=404, detail= "Post not found") 
        cur.execute(
            """
            Insert into post_reactions (user_id, post_id,reaction) 
            values(%s,%s,%s)
            on conflict (user_id, post_id)
            do update set reaction = excluded.reaction
            returning user_id,post_id,reaction
            """,
            (user["id"],post_id,reaction),
        )
        puted_reaction = cur.fetchone()
        con.commit()
        return puted_reaction
    
@router.get("/posts/{post_id}/reaction")
def get_reactions(post_id:int):
    with(
        get_db_connection() as con,
        con.cursor (cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            "select 1 from posts where id = %s", 
            (post_id,),
        )
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail= "Post not found") 
        cur.execute(
            """
            SELECT count(*) filter (where reaction=1) as likes,
            count(*) filter (where reaction = -1) as dislikes
            from post_reactions
            where post_id = %s
            """,
            (post_id,),
        )
        reactions=cur.fetchone()
        return reactions
    
@router.patch("/posts/{post_id}/moderation")
def moderate_post(
    post_id:int,
    data: PostModeration,
    user= Depends(get_current_user)
):
    if user["role"] not in ("moderator","admin"):
        raise HTTPException(status_code=403,detail="Only moderator can do this")
    reason = data.reason.strip()
    
    if not reason:
        raise HTTPException(status_code=422, detail="Reason is required")
    
    is_hidden = data.action == "hide"
    
    with (
        get_db_connection() as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            """
            update posts
            set is_hidden = %s
            where id = %s
            returning id, is_hidden
            """,
           (is_hidden,post_id), 
        )
        post = cur.fetchone()
        if post is None:
            raise HTTPException(status_code=404, detail="post not found")
        cur.execute(
            """
            insert into moderation_logs
            (moderator_id , target_type, target_id, action,reason)
            values (%s,%s,%s,%s,%s)
            """,
            (user["id"],"post",post_id,data.action,reason),
        )
        con.commit()
        return{
            "message": "Moderator action completed",
            "post":post,
            "action": data.action,
            "reason":reason,
        }