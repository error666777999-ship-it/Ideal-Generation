from psycopg2.extras import RealDictCursor
from psycopg2.errors import ForeignKeyViolation

from app.db.database import get_connection, release_connection


# Обычные комментарии к темам

def get_topic_comments(topic_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, topic_id, body
                FROM comments
                WHERE topic_id = %s
                ORDER BY id
                """,
                (topic_id,),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)


def create_topic_comment(topic_id: int, body: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO comments (topic_id, body)
                VALUES (%s, %s)
                RETURNING id, topic_id, body
                """,
                (topic_id, body),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    except ForeignKeyViolation:
        return None

    finally:
        release_connection(conn)


def update_topic_comment(topic_id: int, comment_id: int, body: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE comments
                SET body = %s
                WHERE topic_id = %s AND id = %s
                RETURNING id, topic_id, body
                """,
                (body, topic_id, comment_id),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    finally:
        release_connection(conn)


def delete_topic_comment(topic_id: int, comment_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                DELETE FROM comments
                WHERE topic_id = %s AND id = %s
                RETURNING id, topic_id, body
                """,
                (topic_id, comment_id),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    finally:
        release_connection(conn)


# Комментарии к публикациям

def post_exists(post_id: int):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM posts WHERE id = %s",
                (post_id,),
            )

            return cur.fetchone() is not None

    finally:
        release_connection(conn)


def get_post_comments(post_id: int, limit: int, offset: int, sort: str):
    order = "ASC" if sort == "oldest" else "DESC"

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                SELECT
                    post_comments.id,
                    post_comments.post_id,
                    post_comments.user_id,
                    users.username AS author,
                    post_comments.body,
                    post_comments.created_at
                FROM post_comments
                JOIN users ON users.id = post_comments.user_id
                WHERE post_comments.post_id = %s
                  AND post_comments.is_hidden = FALSE
                ORDER BY post_comments.created_at {order},
                         post_comments.id {order}
                LIMIT %s OFFSET %s
                """,
                (post_id, limit, offset),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)


def create_post_comment(post_id: int, user_id: int, body: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO post_comments (post_id, user_id, body)
                VALUES (%s, %s, %s)
                RETURNING id, post_id, user_id, body, created_at
                """,
                (post_id, user_id, body),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    except ForeignKeyViolation:
        return None

    finally:
        release_connection(conn)


def get_post_comment_author(post_id: int, comment_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT user_id
                FROM post_comments
                WHERE id = %s AND post_id = %s
                """,
                (comment_id, post_id),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def update_post_comment(
    post_id: int,
    comment_id: int,
    body: str,
):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE post_comments
                SET body = %s
                WHERE id = %s AND post_id = %s
                RETURNING id, post_id, user_id, body, created_at
                """,
                (body, comment_id, post_id),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    finally:
        release_connection(conn)


def delete_post_comment(post_id: int, comment_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                DELETE FROM post_comments
                WHERE id = %s AND post_id = %s
                RETURNING id, post_id, user_id, body, created_at
                """,
                (comment_id, post_id),
            )

            comment = cur.fetchone()

        conn.commit()
        return comment

    finally:
        release_connection(conn)


def moderate_post_comment(
    post_id: int,
    comment_id: int,
    moderator_id: int,
    action: str,
    reason: str,
):
    is_hidden = action == "hide"

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE post_comments
                SET is_hidden = %s
                WHERE id = %s AND post_id = %s
                RETURNING id, post_id, is_hidden
                """,
                (is_hidden, comment_id, post_id),
            )

            comment = cur.fetchone()

            if comment is None:
                return None

            cur.execute(
                """
                INSERT INTO moderation_logs (
                    moderator_id,
                    target_type,
                    target_id,
                    action,
                    reason
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    moderator_id,
                    "comment",
                    comment_id,
                    action,
                    reason,
                ),
            )

        conn.commit()
        return comment

    finally:
        release_connection(conn)
