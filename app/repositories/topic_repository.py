from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection
from psycopg2.errors import ForeignKeyViolation

def get_topic(topic_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, season, title, description
                FROM topics
                WHERE id = %s
                """,
                (topic_id,),
            )
            return cur.fetchone()
    finally:
        release_connection(conn)


def get_topics():
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, season, title, description
                FROM topics
                ORDER BY id
                """
            )
            return cur.fetchall()
    finally:
        release_connection(conn)


def create_topic(season, title, description):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO topics (season, title, description)
                VALUES (%s, %s, %s)
                RETURNING id, season, title, description
                """,
                (season, title, description),
            )
            topic = cur.fetchone()
        conn.commit()
        return topic
    finally:
        release_connection(conn)


def rename_topic(topic_id, title):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE topics
                SET title = %s
                WHERE id = %s
                RETURNING id, season, title, description
                """,
                (title, topic_id),
            )
            topic = cur.fetchone()
        conn.commit()
        return topic
    finally:
        release_connection(conn)


def delete_topic(topic_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                DELETE FROM topics
                WHERE id = %s
                RETURNING id, season, title, description
                """,
                (topic_id,),
            )
            topic = cur.fetchone()

        conn.commit()
        return topic

    except ForeignKeyViolation:
        conn.rollback()
        return "has_posts"

    finally:
        release_connection(conn)