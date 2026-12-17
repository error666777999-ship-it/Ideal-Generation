from psycopg2.extras import RealDictCursor

from app.db.database import get_connection, release_connection


def update_profile(user_id: int, avatar_id: str, bio: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """UPDATE users SET avatar_id=%s, bio=COALESCE(%s,bio) WHERE id=%s
                   RETURNING id, username, bio, avatar_id""",
                (avatar_id, bio.strip() if bio is not None else None, user_id),
            )
            row = cur.fetchone()
        conn.commit()
        return dict(row) if row else None
    finally:
        release_connection(conn)


def public_profile(username: str) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """SELECT u.id, u.username, u.bio, u.avatar_id, r.name AS role,
                          (SELECT count(*) FROM posts p WHERE p.author_id=u.id AND p.is_hidden=false) AS posts_count,
                          (SELECT count(*) FROM quiz_attempts qa WHERE qa.user_id=u.id AND qa.completed_at IS NOT NULL) AS completed_quizzes
                   FROM users u JOIN roles r ON r.id=u.role_id
                   WHERE lower(u.username)=lower(%s)""", (username,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        profile = dict(row)
        profile["public_stats"] = {
            "posts_count": profile.pop("posts_count"),
            "completed_quizzes": profile.pop("completed_quizzes"),
        }
        profile.pop("id", None)
        conn.rollback()
        return profile
    finally:
        release_connection(conn)


def user_id_by_username(username: str) -> int | None:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE lower(username)=lower(%s)", (username,))
            row = cur.fetchone()
        return row[0] if row else None
    finally:
        release_connection(conn)
