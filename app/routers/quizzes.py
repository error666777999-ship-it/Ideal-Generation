from fastapi import APIRouter, HTTPException,Depends
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field
from app.db.database import get_connection, release_connection
from app.routers.auth import get_current_user

router = APIRouter()

class QuizCreate(BaseModel):
    title:str = Field(min_length=3, max_length=200)
    description:str | None= None
class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=3,max_length=1000)
    options:list[str] = Field(min_length=2,max_length=10)
    correct_option:int = Field(ge=0)
class QuizAnswerCreate(BaseModel):
    question_id:int
    option_id:int


@router.post("/quizzes",status_code=201)
def create_quiz(data:QuizCreate,current_user: dict=Depends(get_current_user)):
    title = data.title.strip()
    if not title:
        raise HTTPException(status_code=422,detail="Quiz title cannot be empty")
    description = data.description.strip() if data.description else None
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                Insert into quizzes (author_id,title, description)
                values (%s,%s,%s)
                returning id,author_id, title, description, created_at
                """,
                (current_user["id"], title, description),
            )
            quiz = cur.fetchone()
        conn.commit()
        return quiz
    finally:
        release_connection(conn)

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
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor)as cur:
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
        conn.commit()
        return {
            "question":question,
            "options":options
        }
    finally:
        release_connection(conn)
    
@router.get ("/quizzes/{quiz_id}")
def get_quiz(quiz_id:int, current_user:dict = Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id, author_id , title, description,created_at
                from quizzes
                where id = %s and is_hidden = FALSE
                """,
                (quiz_id,),
            )
            quiz = cur.fetchone()
            if not quiz:
                raise HTTPException(status_code=404, detail="Quiz not found")
            cur.execute(
                """
                select  q.id AS question_id, q.question_text, q.position AS question_position,
                o.id AS option_id, o.option_text, o.position AS option_position
                from quiz_questions q
                LEFT JOIN quiz_options o ON o.question_id = q.id
                where q.quiz_id =%s
                order by q.position, o.position
                """,
                (quiz_id,),
            )
            rows = cur.fetchall()
        questions = {}
        
        for row in rows:
            question_id = row["question_id"]
            
            if question_id not in questions:
                questions[question_id] = {
                    "id":question_id,
                    "question_text":row["question_text"],
                    "position":row["question_position"],
                    "options":[]
                }
            if row["option_id"] is not None:
                questions[question_id]["options"].append({
                    "id":row["option_id"],
                    "option_text":row["option_text"],
                    "position":row["option_position"]
                })
        quiz["questions"] = list(questions.values())
        return quiz
    finally:
        release_connection(conn)

@router.post("/quizzes/{quiz_id}/start", status_code=201)
def start_attempts(quiz_id:int,current_user:dict=Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor (cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id from quizzes where id = %s and is_hidden = FALSE
                """,
                (quiz_id,),
            )
            quiz = cur.fetchone()
            
            if not quiz:
                raise HTTPException(status_code=404,detail="Quiz not found")
            cur.execute(
                """
                select count(*) as total_questions
                from quiz_questions
                where quiz_id =%s
                """,
                (quiz_id,),
            )
            total_questions = cur.fetchone()["total_questions"]
            if total_questions == 0:
                raise HTTPException( status_code= 400,detail="Quiz has no question")
            cur.execute(
                """
                insert into quiz_attempts
                (quiz_id,user_id,total_questions)
                values (%s,%s,%s)
                returning id, quiz_id, user_id, score,
                total_questions, started_at
                """,
                (quiz_id,current_user["id"],total_questions),
            )
            attempt = cur.fetchone()
            conn.commit()
        return attempt
    finally:
        release_connection(conn)

@router.post("/quiz-attempts/{attempt_id}/answer",status_code=201)
def submit_quiz_answer(attempt_id:int, data:QuizAnswerCreate, current_user:dict= Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor)as cur:
            cur.execute(
                """
                select id,quiz_id , completed_at
                from quiz_attempts
                where id = %s and user_id =%s
                for update
                """,
                (attempt_id, current_user["id"]),
            )
            attempt= cur.fetchone()
            if not attempt:
                raise HTTPException(status_code=404,detail="Attempt not found")
            if attempt["completed_at"] is not None:
                raise HTTPException(status_code=409, detail="Attempt is already completed")
            cur.execute(
                """
                select id
                from quiz_answers
                where attempt_id = %s and question_id = %s
                """,
                (attempt_id, data.question_id),
            )
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="Question already answered")
            
            cur.execute(
                """
                SELECT qo.id, qo.is_correct
                FROM quiz_options qo
                JOIN quiz_questions qq ON qq.id = qo.question_id
                WHERE qo.id = %s
                AND qq.id = %s
                AND qq.quiz_id = %s
                """,
                (data.option_id,data.question_id,attempt["quiz_id"]),
            )
            option = cur.fetchone()
            if not option:
                raise HTTPException(status_code=422,detail="Option does not belong to this question")
            is_correct= option["is_correct"]
            
            cur.execute(
                """
                insert into quiz_answers
                (attempt_id, question_id, option_id,is_correct)
                values(%s,%s,%s,%s)
                returning id,attempt_id, question_id, option_id, answered_at
                """,
                (attempt_id,data.question_id,data.option_id,is_correct)
            )
            answer= cur.fetchone()
            
            if is_correct:
                cur.execute(
                    """
                    update quiz_attempts 
                    set score = score+1
                    where id = %s
                    """,
                    (attempt_id,),
                )
            conn.commit()
        return{
            "message":"Answer saved",
            "answer":answer
        }
    finally:
        release_connection(conn)
    
@router.post("/quiz-attempts/{attempt_id}/finish")
def finish_quiz (attempt_id:int, current_user:dict=Depends(get_current_user)):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor)as cur:
    # Находим попытку пользователя
            cur.execute(
                """
                select id, quiz_id, score,total_questions, completed_at
                from quiz_attempts 
                where id = %s and user_id= %s
                for update
                """,
                (attempt_id, current_user["id"]),
            )
            attempt = cur.fetchone()

            if not attempt:
                raise HTTPException(status_code=404,detail="Attempt not found")
    # Проверяем, не завершена ли попытка
            if attempt["completed_at"] is not None:
                raise HTTPException(status_code=409, detail="Attempt already completed")
    # Считаем количество ответов
            cur.execute(
                """
                select count(*) as answered_questions
                from quiz_answers
                where attempt_id = %s
                """,
                (attempt_id,),
            )
            answered_questions = cur.fetchone()["answered_questions"]
            if answered_questions < attempt["total_questions"]:
                raise HTTPException(status_code=400,detail="Not all questions have been answered")
    # complete attempt
            cur.execute(
                """
                update quiz_attempts
                set completed_at = Now()
                where id = %s
                returning id,score,total_questions,started_at,completed_at
                """,
                (attempt_id,),
            )
            result = cur.fetchone()
            conn.commit()
        return result
    finally:
        release_connection(conn)