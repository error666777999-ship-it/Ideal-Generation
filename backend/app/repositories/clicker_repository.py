from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection


def add_pm(user_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE users
                SET pm_balance = pm_balance + 1
                WHERE id = %s
                RETURNING pm_balance
                """,
                (user_id,),
            )
            result = cur.fetchone()

        conn.commit()
        return result
    finally:
        release_connection(conn)