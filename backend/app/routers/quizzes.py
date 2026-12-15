from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.schemas.quizzes import (
    QuizCreate,
    QuestionCreate,
    QuizAnswerCreate,
)
from app.services import quiz_service
from app.services.quiz_service import QuizError


router = APIRouter()


def handle_error(error):
    raise HTTPException(
        status_code=error.status_code,
        detail=error.detail,
    )


@router.post("/quizzes", status_code=201)
def create_quiz(
    data: QuizCreate,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.create_quiz(data, current_user)
    except QuizError as error:
        handle_error(error)


@router.post("/quizzes/{quiz_id}/questions", status_code=201)
def add_question(
    quiz_id: int,
    data: QuestionCreate,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.add_question(quiz_id, data, current_user)
    except QuizError as error:
        handle_error(error)


@router.get("/quizzes/{quiz_id}")
def get_quiz(
    quiz_id: int,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.get_quiz(quiz_id)
    except QuizError as error:
        handle_error(error)


@router.post("/quizzes/{quiz_id}/start", status_code=201)
def start_attempts(
    quiz_id: int,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.start_attempt(quiz_id, current_user)
    except QuizError as error:
        handle_error(error)


@router.post("/quiz-attempts/{attempt_id}/answer", status_code=201)
def submit_quiz_answer(
    attempt_id: int,
    data: QuizAnswerCreate,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.submit_answer(attempt_id, data, current_user)
    except QuizError as error:
        handle_error(error)


@router.post("/quiz-attempts/{attempt_id}/finish")
def finish_quiz(
    attempt_id: int,
    current_user: dict = Depends(get_current_user),
):
    try:
        return quiz_service.finish_attempt(attempt_id, current_user)
    except QuizError as error:
        handle_error(error)
        
@router.get("/quizzes")
def get_quizzes(
    limit: int = 20,
    offset: int = 0,
):
    try:
        return quiz_service.get_quizzes(limit, offset)
    except QuizError as error:
        handle_error(error)