from contextlib import closing
from fastapi import APIRouter, HTTPException,Depends
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field
from database import get_connection
from api import get_current_user

router = APIRouter()

class QuizCreate(BaseModel):
    title:str = Field(min_length=3, max_length=200)
    decription:str |None= None
class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=3,max_length=1000)
    options:list[str] = Field(min_length=2,max_length=10)
    correct_option:int = Field(ge=0)
 
@router.post("/quizzes",status_code=201)
def create_quiz(data:QuizCreate,current_user: dict=Depends(get_current_user)):
    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=422,detail="Quiz title cannot be empty")
    description = data.decription.strip() if data.decription else None
    
    with(
        closing (get_connection()) as con,
        con.cursor(cursor_factory=RealDictCursor) as cur,
    ):
        cur.execute(
            """
            Insert into quizzes (author_id,title, description)
            values (%s,%s,%s)
            returning id,author_id, title, description, created_at
            """,
            (current_user["id"], title, description),
        )
        quiz = cur.fetchone()
        con.commit()
    return quiz

@router.post("/quizzes/{quiz_id}/questions",status_code=201)
def add_question(quiz_id:int, data:QuestionCreate,current_user:dict = Depends(get_current_user)):
    question_text = data.question_text.strip()
    options = [option.strip() for option in data.options]
    if not question_text:
        raise HTTPException(status_code=422,detail="Question cannot be empty")
    if any(not option for option in options):
        raise HTTPException(status_code=422,detail="Options cannot be empty")
    if len(set(option.lower()for option in options)) != len(options):
        raise HTTPException(status_code=422,detail="Duplicate options are not allowed")
    if data.correct_option >= len(options):
        raise HTTPException(status_code=422, detail="Invalid correct option index")

    with(
        closing(get_connection())as con,
        con.cursor(cursor_factory=RealDictCursor)as cur,
    ):
        cur.execute(
            """
            select id, author_id
            from quizzes
            where id = %s
            """,
            (quiz_id,),
        )
        quiz= cur.fetchone()
        if not quiz:
            raise HTTPException(status_code=404,detail="Quiz not found")
        if quiz["author_id"] != current_user["id"] and current_user["role"]!= "admin":
            raise HTTPException(status_code=403, detail="u cannot edit this quiz")
        
        cur.execute(
            """
            insert into quiz_questions(quiz_id,question_text,position)
            values (
                %s,
                %s,
                (select coalesce(max(position),0)+1
                from quiz_questions 
                where quiz_id =%s)
            )
            returning id,quiz_id,question_text,position
            """,
            (quiz_id,question_text,quiz_id)
        )
        question = cur.fetchone()
        question_id = question["id"]
        
        cur.executemany(
            """
            insert into quiz_options(question_id,option_text,is_correct,position)
            values (%s,%s,%s,%s)
            """,
            [
                (
                    question_id,
                    option,
                    index == data.correct_option,
                    index+1
                )
                for index, option in enumerate(options)
            ]
        )
        con.commit()
    return {
        "question":question,
        "options":options
    }