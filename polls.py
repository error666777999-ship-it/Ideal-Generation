from contextlib import closing
from fastapi import APIRouter, HTTPException,Depends
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field
from database import get_connection, release_connection
from api import get_current_user

router = APIRouter()

class PollCreate(BaseModel):
    allow_multiple: bool = False
    allow_change: bool= True
    options:list[str] = Field(min_length=2, max_length=10)
class VoteCreate(BaseModel):
    option_ids:list[int] = Field(min_length=1,max_length=10)

@router.post("/posts/{post_id}/poll", status_code=201)
def create_poll(
    post_id:int,
    data:PollCreate,
    user = Depends(get_current_user)
):
    if user["role"] not in ("author","admin"):
        raise HTTPException (status_code=403 , detail="only author can create polls")
    options = [option.strip() for option in data.options]
    
    if any(not option for option in options):
        raise HTTPException(status_code=422,detail="Poll options cannot be empty")
    
    if len(set(option.casefold() for option in options)) != len(options):
        raise HTTPException(status_code=422,detail="Poll options cannot be  duplicated")
    conn = get_connection() 
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id, author_id
                from posts
                where id = %s
                """,
                (post_id,),
            )
            post = cur.fetchone()
            if post is None:
                raise HTTPException(status_code=404,detail="post not found")
            
            if user["role"] != "admin" and post["author_id"] != user["id"]:
                raise HTTPException(status_code=403,detail="U can only add a poll to your own post")
            cur.execute(
                """
                INSERT into polls (post_id , allow_multiple, allow_change)
                values (%s,%s,%s)
                returning id,post_id,allow_multiple,allow_change,created_at
                """,
                (post_id,data.allow_multiple, data.allow_change)
            )   
            poll = cur.fetchone()
            cur.executemany(
                """
                insert into poll_options (poll_id,option_text,position)
                values (%s,%s,%s)
                """,
                [
                    (poll["id"],option,position)
                    for position,option in enumerate (options,start=1)
                ]
            )
        conn.commit()
        return {
            "poll":poll,
            "options":options
        }
    finally:
        release_connection(conn)
        
@router.post("/polls/{poll_id}/vote")
def vote_poll(
    poll_id:int,
    data:VoteCreate,
    user = Depends(get_current_user)
):
    option_ids = data.option_ids
    
    if len(set(option_ids)) != len(option_ids):
        raise HTTPException(status_code=422,detail="Duplicate options are not allowed")
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id,allow_multiple,allow_change 
                from polls
                where id = %s
                """,
                (poll_id,),
            )
            poll = cur.fetchone()
            if poll is None:
                raise HTTPException(status_code=404,detail="poll not found")
            if not poll ["allow_multiple"] and len(option_ids)>1:
                raise HTTPException(status_code=422, detail="Only one option can be selected")
            cur.execute(
                """
                select id
                from poll_options
                where poll_id = %s and id=ANY(%s)
                """,
                (poll_id,option_ids),
            )
            valid_options= cur.fetchall() 
            if len(valid_options) != len(option_ids):
                raise HTTPException (status_code=422,detail="One or more options do not belong to this poll")
            cur.execute(
                """
                select option_id
                from poll_votes
                where poll_id =%s and user_id =%s
                """,
                (poll_id, user["id"]),
            )
            previous_vote = cur.fetchall()
            if previous_vote and not poll["allow_change"]:
                raise HTTPException(status_code=409, detail="u have already voted")
            if previous_vote:
                cur.execute(
                    """
                    Delete from poll_votes
                    where poll_id=%s and user_id =%s
                    """,
                    (poll_id,user["id"]),
                )
            cur.executemany(
                """
                insert into poll_votes (poll_id,option_id,user_id)
                values (%s,%s,%s)
                """,
                [
                    (poll_id,option_id,user["id"])
                    for option_id in option_ids
                ]
            )
        conn.commit()
        return{
            "message":"Vote submitted successfully",
            "poll_id":poll_id,
            "selected_options":option_ids
        }
    finally:
        release_connection(conn)
        
@router.get("/polls/{poll_id}/results")
def get_poll_results(poll_id:int, user= Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory= RealDictCursor) as cur:
            cur.execute(
                """
                select id
                from polls 
                where id = %s
                """,
                (poll_id,),
            )
            poll= cur.fetchone()
            if poll is None:
                raise HTTPException(status_code=404, detail="poll not found")
            cur.execute(
                """
                select po.id as option_id,po.option_text,
                COUNT(pv.id)as votes_count,
                COUNT(DISTINCT pv.user_id) AS voters_count
                from poll_options po
                LEFT JOIN poll_votes pv on pv.option_id =po.id and pv.poll_id = po.poll_id
                where po.poll_id =%s
                group by po.id,po.option_text,po.position
                order by po.position
                """,
                (poll_id,),
            )
            options = cur.fetchall()
            total_votes = sum(option["votes_count"]for option in options)
            
            cur.execute(
                """
                select count(distinct user_id) as total_voters
                from poll_votes
                where poll_id = %s
                """,
                (poll_id,),
            )
            total_voters = cur.fetchone()["total_voters"]
            
            for option in options:
                if total_votes>0:
                    option["percentage"] = round(
                        option["votes_count"] / total_votes * 100,2
                    )
                else:
                    option["percentage"] = 0
        return{
            "poll_id":poll_id,
            "total_votes": total_votes,
            "total_voters": total_voters,
            "options":options
        }
    finally:
        release_connection(conn)