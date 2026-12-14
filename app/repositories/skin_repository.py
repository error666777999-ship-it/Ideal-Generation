from psycopg2.extras import RealDictCursor
from app.db.database import get_connection, release_connection


def create_skin(user_id, name, image_url, model_type):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO user_skins (
                    user_id,
                    name,
                    image_url,
                    model_type
                )
                VALUES (%s, %s, %s, %s)
                RETURNING id, user_id, name, image_url,
                          model_type, is_active, created_at
                """,
                (user_id, name, image_url, model_type),
            )
            skin = cur.fetchone()

        conn.commit()
        return skin
    finally:
        release_connection(conn)


def get_user_skins(user_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, name, image_url, model_type,
                       is_active, created_at
                FROM user_skins
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,),
            )
            return cur.fetchall()
    finally:
        release_connection(conn)
        
def activate_skin(user_id, skin_id):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor)as cur:
            cur.execute(
                """
                select id
                from users
                where id = %s
                for update
                """,
                (user_id,),
            )
            if cur.fetchone() is None:
                conn.rollback()
                return None
            cur.execute(
                """
                select id
                from user_skins
                where id = %s and user_id = %s
                """,
                (skin_id,user_id)
            )
            if cur.fetchone() is None:
                conn.rollback()
                return None
            
            cur.execute(
                """
                update user_skins
                set is_active = FALSE
                where user_id = %s and is_active = TRUE
                """,
                (user_id,),
            )
            
            cur.execute(
                """
                update user_skins
                set is_active = TRUE
                where id = %s and user_id = %s
                returning id,name,image_url,model_type,is_active,created_at
                """,
                (skin_id, user_id),
            )
            skin = cur.fetchone()
            
        conn.commit()
        return skin
    finally:
        release_connection(conn)