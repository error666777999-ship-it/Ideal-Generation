from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection


def create_quiz(author_id, title, description):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO quizzes (author_id, title, description)
                VALUES (%s, %s, %s)
                RETURNING id, author_id, title, description, created_at
                """,
                (author_id, title, description),
            )
            quiz = cur.fetchone()
        conn.commit()
        return quiz
    finally:
        release_connection(conn)


def get_quiz_author(quiz_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id, author_id FROM quizzes WHERE id = %s",
                (quiz_id,),
            )
            return cur.fetchone()
    finally:
        release_connection(conn)


def create_question(quiz_id, question_text, options, correct_option):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO quiz_questions (quiz_id, question_text, position)
                VALUES (
                    %s, %s,
                    (SELECT COALESCE(MAX(position), 0) + 1
                     FROM quiz_questions WHERE quiz_id = %s)
                )
                RETURNING id, quiz_id, question_text, position
                """,
                (quiz_id, question_text, quiz_id),
            )
            question = cur.fetchone()

            cur.executemany(
                """
                INSERT INTO quiz_options
                (question_id, option_text, is_correct, position)
                VALUES (%s, %s, %s, %s)
                """,
                [
                    (question["id"], option, index == correct_option, index + 1)
                    for index, option in enumerate(options)
                ],
            )

        conn.commit()
        return {"question": question, "options": options}
    finally:
        release_connection(conn)


def get_quiz(quiz_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, author_id, title, description, created_at
                FROM quizzes
                WHERE id = %s AND is_hidden = FALSE
                """,
                (quiz_id,),
            )
            quiz = cur.fetchone()

            if quiz is None:
                return None

            cur.execute(
                """
                SELECT q.id AS question_id, q.question_text,
                       q.position AS question_position,
                       o.id AS option_id, o.option_text,
                       o.position AS option_position
                FROM quiz_questions q
                LEFT JOIN quiz_options o ON o.question_id = q.id
                WHERE q.quiz_id = %s
                ORDER BY q.position, o.position
                """,
                (quiz_id,),
            )
            rows = cur.fetchall()

        questions = {}

        for row in rows:
            question_id = row["question_id"]

            if question_id not in questions:
                questions[question_id] = {
                    "id": question_id,
                    "question_text": row["question_text"],
                    "position": row["question_position"],
                    "options": [],
                }

            if row["option_id"] is not None:
                questions[question_id]["options"].append({
                    "id": row["option_id"],
                    "option_text": row["option_text"],
                    "position": row["option_position"],
                })

        quiz["questions"] = list(questions.values())
        return quiz
    finally:
        release_connection(conn)


def get_quiz_question_count(quiz_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT COUNT(*) AS total_questions
                FROM quiz_questions
                WHERE quiz_id = %s
                """,
                (quiz_id,),
            )
            return cur.fetchone()["total_questions"]
    finally:
        release_connection(conn)


def create_attempt(quiz_id, user_id, total_questions):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO quiz_attempts (quiz_id, user_id, total_questions)
                VALUES (%s, %s, %s)
                RETURNING id, quiz_id, user_id, score,
                          total_questions, started_at
                """,
                (quiz_id, user_id, total_questions),
            )
            attempt = cur.fetchone()
        conn.commit()
        return attempt
    finally:
        release_connection(conn)


def save_answer(attempt_id, user_id, question_id, option_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, quiz_id, completed_at
                FROM quiz_attempts
                WHERE id = %s AND user_id = %s
                FOR UPDATE
                """,
                (attempt_id, user_id),
            )
            attempt = cur.fetchone()

            if not attempt:
                return "not_found"

            if attempt["completed_at"] is not None:
                return "completed"

            cur.execute(
                """
                SELECT id FROM quiz_answers
                WHERE attempt_id = %s AND question_id = %s
                """,
                (attempt_id, question_id),
            )

            if cur.fetchone():
                return "already_answered"

            cur.execute(
                """
                SELECT qo.id, qo.is_correct
                FROM quiz_options qo
                JOIN quiz_questions qq ON qq.id = qo.question_id
                WHERE qo.id = %s
                  AND qq.id = %s
                  AND qq.quiz_id = %s
                """,
                (option_id, question_id, attempt["quiz_id"]),
            )
            option = cur.fetchone()

            if not option:
                return "invalid_option"

            cur.execute(
                """
                INSERT INTO quiz_answers
                (attempt_id, question_id, option_id, is_correct)
                VALUES (%s, %s, %s, %s)
                RETURNING id, attempt_id, question_id, option_id, answered_at
                """,
                (attempt_id, question_id, option_id, option["is_correct"]),
            )
            answer = cur.fetchone()

            if option["is_correct"]:
                cur.execute(
                    """
                    UPDATE quiz_attempts
                    SET score = score + 1
                    WHERE id = %s
                    """,
                    (attempt_id,),
                )

        conn.commit()
        return {"message": "Answer saved", "answer": answer}
    finally:
        release_connection(conn)


def finish_attempt(attempt_id, user_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, quiz_id, score, total_questions, completed_at
                FROM quiz_attempts
                WHERE id = %s AND user_id = %s
                FOR UPDATE
                """,
                (attempt_id, user_id),
            )
            attempt = cur.fetchone()

            if not attempt:
                return "not_found"

            if attempt["completed_at"] is not None:
                return "completed"

            cur.execute(
                """
                SELECT COUNT(*) AS answered_questions
                FROM quiz_answers
                WHERE attempt_id = %s
                """,
                (attempt_id,),
            )
            answered = cur.fetchone()["answered_questions"]

            if answered < attempt["total_questions"]:
                return "not_all_answered"

            cur.execute(
                """
                UPDATE quiz_attempts
                SET completed_at = NOW()
                WHERE id = %s
                RETURNING id, score, total_questions, started_at, completed_at
                """,
                (attempt_id,),
            )
            result = cur.fetchone()

        conn.commit()
        return result
    finally:
        release_connection(conn)
        
def get_quizzes(limit, offset):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    q.id,
                    q.title,
                    q.description,
                    q.created_at,
                    u.username AS author,
                    COUNT(DISTINCT qq.id) AS questions_count,
                    COUNT(DISTINCT qa.id) AS attempts_count
                FROM quizzes q
                JOIN users u ON u.id = q.author_id
                LEFT JOIN quiz_questions qq ON qq.quiz_id = q.id
                LEFT JOIN quiz_attempts qa ON qa.quiz_id = q.id
                WHERE q.is_hidden = FALSE
                GROUP BY q.id, u.username
                ORDER BY q.created_at DESC
                LIMIT %s OFFSET %s
                """,
                (limit, offset),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)