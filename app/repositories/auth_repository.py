from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection


def create_user(username: str, password_hash: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT id FROM roles WHERE name = %s",
                ("user",),
            )
            role = cur.fetchone()

            if role is None:
                return None, "role_not_found"

            cur.execute(
                """
                INSERT INTO users (username, password_hash, role_id)
                VALUES (%s, %s, %s)
                ON CONFLICT (username) DO NOTHING
                RETURNING id, username, role_id
                """,
                (username, password_hash, role["id"]),
            )

            user = cur.fetchone()

            if user is None:
                return None, "username_exists"

        conn.commit()
        return user, None

    finally:
        release_connection(conn)


def get_user_by_username(username: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    users.id,
                    users.username,
                    users.password_hash,
                    roles.name AS role
                FROM users
                JOIN roles ON roles.id = users.role_id
                WHERE users.username = %s
                """,
                (username,),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def create_session(
    user_id: int,
    access_token_hash: str,
    refresh_token_hash: str,
):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO sessions (
                    token_hash,
                    refresh_token_hash,
                    user_id,
                    expires_at,
                    refresh_expires_at
                )
                VALUES (
                    %s,
                    %s,
                    %s,
                    NOW() + INTERVAL '15 minutes',
                    NOW() + INTERVAL '30 days'
                )
                """,
                (access_token_hash, refresh_token_hash, user_id),
            )

        conn.commit()

    finally:
        release_connection(conn)


def get_user_by_access_token(token_hash: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    users.id,
                    users.username,
                    users.bio,
                    roles.name AS role
                FROM sessions
                JOIN users ON users.id = sessions.user_id
                JOIN roles ON roles.id = users.role_id
                WHERE sessions.token_hash = %s
                  AND sessions.expires_at > NOW()
                """,
                (token_hash,),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def delete_session(token_hash: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                DELETE FROM sessions AS s
                USING users AS u
                WHERE s.token_hash = %s
                  AND s.expires_at > NOW()
                  AND u.id = s.user_id
                RETURNING u.username, s.started_at
                """,
                (token_hash,),
            )

            session = cur.fetchone()

        conn.commit()
        return session

    finally:
        release_connection(conn)


def update_user_bio(user_id: int, bio: str):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE users
                SET bio = %s
                WHERE id = %s
                RETURNING id, username, bio
                """,
                (bio, user_id),
            )

            user = cur.fetchone()

        conn.commit()
        return user

    finally:
        release_connection(conn)

def refresh_session (old_refresh_hash, new_access_hash, new_refresh_hash):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                update sessions
                set token_hash = %s,refresh_token_hash = %s,
                    expires_at = NOW() + INTERVAL '15 minutes',
                    refresh_expires_at = NOW() + INTERVAL '30 days'
                where refresh_token_hash = %s
                    and refresh_expires_at > NOW()
                returning user_id
                """,
                (new_access_hash,new_refresh_hash,old_refresh_hash),
            )
            session = cur.fetchone()
        conn.commit()
        return session
    finally:
        release_connection(conn)
        
def get_user_sessions(user_id:int):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                select id, started_at, expires_at, refresh_expires_at
                from sessions
                where user_id = %s and refresh_expires_at > now()
                order by started_at desc
                """,
                (user_id,),
            )
            
            return cur.fetchall()
    finally:
        release_connection(conn)
        
def delete_user_session(user_id:int,session_id:int):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                delete from sessions
                where id = %s and user_id = %s
                returning id
                """,
                (session_id,user_id),
            )
            session = cur.fetchone()
        conn.commit()
        return session
    finally:
        release_connection(conn)