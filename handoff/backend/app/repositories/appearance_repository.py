from psycopg2.extras import RealDictCursor, Json

from app.db.database import get_connection, release_connection

DEFAULT_COLORS = {
    "skin": "#e6bb93", "hair": "#e6ddc3", "outfit": "#eee8db",
    "detail": "#e8b94e", "eyes": "#55ad63",
}


def get_appearance(user_id: int) -> dict:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT model_type, colors, updated_at FROM player_appearance WHERE user_id=%s",
                (user_id,),
            )
            skin_row = cur.fetchone()
            skin = dict(skin_row) if skin_row else {
                "model_type": "classic", "colors": DEFAULT_COLORS, "updated_at": None
            }
            cur.execute(
                """SELECT e.slot, i.id AS item_id, i.name, i.description,
                          i.image_url, i.category, e.equipped_at
                   FROM user_equipment e
                   JOIN shop_items i ON i.id=e.item_id
                   WHERE e.user_id=%s ORDER BY e.slot""", (user_id,),
            )
            equipped = [dict(row) for row in cur.fetchall()]
        return {"base_skin": skin, "equipped": equipped}
    finally:
        release_connection(conn)


def save_base_skin(user_id: int, model_type: str, colors: dict) -> dict:
    merged = {**DEFAULT_COLORS, **colors}
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO player_appearance(user_id, model_type, colors)
                   VALUES (%s,%s,%s) ON CONFLICT(user_id) DO UPDATE
                   SET model_type=EXCLUDED.model_type, colors=EXCLUDED.colors,
                       updated_at=now()
                   RETURNING model_type, colors, updated_at""",
                (user_id, model_type, Json(merged)),
            )
            result = dict(cur.fetchone())
        conn.commit()
        return result
    finally:
        release_connection(conn)


def equip(user_id: int, slot: str, item_id: int) -> dict | None:
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id FROM users WHERE id=%s FOR UPDATE", (user_id,))
            if cur.fetchone() is None:
                return None
            cur.execute(
                """SELECT i.id, i.name, i.description, i.image_url, i.category
                   FROM user_items u JOIN shop_items i ON i.id=u.item_id
                   WHERE u.user_id=%s AND u.item_id=%s
                     AND i.item_type='cosmetic' AND i.equipment_slot=%s
                   FOR UPDATE OF i""", (user_id, item_id, slot),
            )
            item = cur.fetchone()
            if item is None:
                conn.rollback()
                return {"error": "not_owned_or_incompatible"}
            cur.execute(
                """INSERT INTO user_equipment(user_id, slot, item_id)
                   VALUES (%s,%s,%s) ON CONFLICT(user_id,slot) DO UPDATE
                   SET item_id=EXCLUDED.item_id, equipped_at=now()
                   RETURNING slot, item_id, equipped_at""",
                (user_id, slot, item_id),
            )
            equipped = dict(cur.fetchone())
        conn.commit()
        return {**dict(item), **equipped}
    finally:
        release_connection(conn)


def unequip(user_id: int, slot: str) -> bool:
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM user_equipment WHERE user_id=%s AND slot=%s", (user_id, slot))
            deleted = cur.rowcount > 0
        conn.commit()
        return deleted
    finally:
        release_connection(conn)
