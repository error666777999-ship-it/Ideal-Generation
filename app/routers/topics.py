from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection
from fastapi import Depends
from app.routers.auth import get_current_user

router = APIRouter()



@router.get("/topics/{topic_id}")
def get_database_topic(topic_id:int):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "Select id, season, title, description "
                "from public.topics Where id = %s",
                (topic_id,),
            )
            topic = cur.fetchone()
        if topic is None:
            raise HTTPException(status_code= 404 , detail= "Topic not found")
        return topic
    finally:
        release_connection(conn)


class TopicCreate(BaseModel):
    season: str
    title:str
    description:str=""
    
@router.post("/topics",status_code=201)
def add_topics(topic : TopicCreate):
    new_topic = {
        "season" : topic.season.strip(),
        "title":topic.title.strip(),
        "description":topic.description.strip(),
    }
    if not new_topic["season"] or not new_topic["title"]:
        raise HTTPException(
            status_code= 422, detail="Season or title are required",
        )
    conn = get_connection()
    try:
        with conn.cursor (cursor_factory= RealDictCursor)as cur:
            cur.execute(
                """
                INSERT INTO topics (season,title,description) 
                values (%s,%s,%s)
                returning id, season,title,description
                """,
                (new_topic["season"],new_topic["title"], new_topic["description"]),
            )
            created_topic = cur.fetchone()
            conn.commit()
        return created_topic
    finally:
        release_connection(conn)
        

class TopicRename(BaseModel):
    title: str

@router.patch("/topics/{topic_id}")
def rename_topic(topic_id:int,data:TopicRename):
    new_title= data.title.strip()
    if not new_title:
        raise HTTPException(status_code= 404, detail= "topic not found")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                Update topics 
                set title = %s
                where id = %s
                returning id,season,title,description
                """,
                (new_title,topic_id),
            )
            update_topic = cur.fetchone()
            if update_topic is None:
                raise HTTPException(status_code= 404, detail= "Topic not found")
        conn.commit()
        return update_topic
    finally:
        release_connection(conn)

@router.delete("/topics/{topic_id}")
def delete_topic(topic_id: int, user=Depends(get_current_user)):
    if user["role"] not in ("moderator","admin"):
        raise HTTPException(status_code=403, detail="Only moderator and admin can delete topics")
    conn = get_connection()
    try:  
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                Delete from topics 
                where id = %s
                returning id,season,title,description
                """,
                (topic_id,),
            )
            deleted_topic = cur.fetchone()
            if deleted_topic is None:
                raise HTTPException(status_code=404, detail="Topic not found" )
            conn.commit()
        return deleted_topic
    finally:
        release_connection(conn)
    
@router.get ("/topics")
def get_database_topics(
    season:str | None= None , 
    q: str | None = None, 
    limit: int = 20,
    offset:int =0, 
    sort: str="oldest",
    ):
    
    if sort not in ("oldest","newest"):
        raise HTTPException(status_code= 422, detail="Sort must be oldest or newest")
    
    if not 1<= limit <= 100 or offset <0:
        raise HTTPException(status_code=422, detail="Limit must be between 1 and 100. offset must be 0 or greater")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor)as cur:
                cur.execute(
                    "select id ,season,title,description "
                    "From topics Order by id"
                )
                topics = cur.fetchall()
            
        if season is not None:
            selected_season = season.strip().casefold()
            topics = [
                topic for topic in topics
                if topic["season"].casefold() == selected_season
            ]  
        if q:
            search_term = q.strip().casefold()
            topics=[
                topic for topic in topics
                if search_term in topic["title"].casefold()
            ]
        if sort == "newest":
            topics.reverse()
        return topics [offset : offset +limit]  
    finally:
        release_connection(conn)