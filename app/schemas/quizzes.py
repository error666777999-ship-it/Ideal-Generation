from pydantic import BaseModel, Field


class QuizCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None


class QuestionCreate(BaseModel):
    question_text: str = Field(min_length=3, max_length=1000)
    options: list[str] = Field(min_length=2, max_length=10)
    correct_option: int = Field(ge=0)


class QuizAnswerCreate(BaseModel):
    question_id: int
    option_id: int