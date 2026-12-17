from psycopg2.extras import RealDictCursor

from app.db.database import get_connection, release_connection


def get_state(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """SELECT s.health, s.total_clicks, s.updated_at, u.pm_balance
                   FROM users u LEFT JOIN clicker_state s ON s.user_id=u.id
                   WHERE u.id=%s""", (user_id,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        result = dict(row)
        result["health"] = result["health"] if result["health"] is not None else 100
        result["total_clicks"] = result["total_clicks"] if result["total_clicks"] is not None else 0
        return result
    finally:
        release_connection(conn)


def click(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO clicker_state(user_id) VALUES (%s)
                   ON CONFLICT(user_id) DO NOTHING""", (user_id,)
            )
            cur.execute("SELECT id FROM users WHERE id=%s FOR UPDATE", (user_id,))
            if cur.fetchone() is None:
                return None
            cur.execute("SELECT health FROM clicker_state WHERE user_id=%s FOR UPDATE", (user_id,))
            health = cur.fetchone()["health"]
            if health <= 0:
                conn.rollback()
                return {"error": "exhausted"}
            cur.execute(
                """UPDATE clicker_state SET health=GREATEST(health-1,0),
                   total_clicks=total_clicks+1, updated_at=now()
                   WHERE user_id=%s""", (user_id,),
            )
            cur.execute("UPDATE users SET pm_balance=pm_balance+1 WHERE id=%s", (user_id,))
            cur.execute(
                """SELECT s.health, s.total_clicks, s.updated_at, u.pm_balance
                   FROM clicker_state s JOIN users u ON u.id=s.user_id WHERE s.user_id=%s""",
                (user_id,),
            )
            result = dict(cur.fetchone())
        conn.commit()
        return result
    finally:
        release_connection(conn)
