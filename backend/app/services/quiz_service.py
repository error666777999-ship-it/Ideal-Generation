from app.repositories import quiz_repository


class QuizError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail


def create_quiz(data, user):
    title = data.title.strip()

    if not title:
        raise QuizError(422, "Quiz title cannot be empty")

    description = data.description.strip() if data.description else None

    return quiz_repository.create_quiz(user["id"], title, description)


def add_question(quiz_id, data, user):
    question_text = data.question_text.strip()
    options = [option.strip() for option in data.options]

    if not question_text:
        raise QuizError(422, "Question cannot be empty")

    if any(not option for option in options):
        raise QuizError(422, "Options cannot be empty")

    if len(set(option.lower() for option in options)) != len(options):
        raise QuizError(422, "Duplicate options are not allowed")

    if data.correct_option >= len(options):
        raise QuizError(422, "Invalid correct option index")

    quiz = quiz_repository.get_quiz_author(quiz_id)

    if not quiz:
        raise QuizError(404, "Quiz not found")

    if quiz["author_id"] != user["id"] and user["role"] != "admin":
        raise QuizError(403, "You cannot edit this quiz")

    return quiz_repository.create_question(
        quiz_id, question_text, options, data.correct_option
    )


def get_quiz(quiz_id):
    quiz = quiz_repository.get_quiz(quiz_id)

    if not quiz:
        raise QuizError(404, "Quiz not found")

    return quiz


def start_attempt(quiz_id, user):
    quiz = quiz_repository.get_quiz(quiz_id)

    if not quiz:
        raise QuizError(404, "Quiz not found")

    total_questions = quiz_repository.get_quiz_question_count(quiz_id)

    if total_questions == 0:
        raise QuizError(400, "Quiz has no question")

    return quiz_repository.create_attempt(
        quiz_id, user["id"], total_questions
    )


def submit_answer(attempt_id, data, user):
    result = quiz_repository.save_answer(
        attempt_id,
        user["id"],
        data.question_id,
        data.option_id,
    )

    errors = {
        "not_found": (404, "Attempt not found"),
        "completed": (409, "Attempt is already completed"),
        "already_answered": (409, "Question already answered"),
        "invalid_option": (422, "Option does not belong to this question"),
    }

    if isinstance(result, str) and result in errors:
        status, detail = errors[result]
        raise QuizError(status, detail)

    return result


def finish_attempt(attempt_id, user):
    result = quiz_repository.finish_attempt(attempt_id, user["id"])

    errors = {
        "not_found": (404, "Attempt not found"),
        "completed": (409, "Attempt already completed"),
        "not_all_answered": (400, "Not all questions have been answered"),
    }

    if isinstance(result, str) and result in errors:
        status, detail = errors[result]
        raise QuizError(status, detail)

    return result

def get_quizzes(limit, offset):
    if not 1 <= limit <= 100 or offset < 0:
        raise QuizError(422, "Invalid pagination")

    return quiz_repository.get_quizzes(limit, offset)