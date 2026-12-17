from psycopg2 import errors
from psycopg2.extras import RealDictCursor

from app.db.database import get_connection, release_connection


def get_active_items():
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, name, description, price, image_url,
                       category, item_type, equipment_slot
                FROM shop_items
                WHERE is_active = TRUE
                ORDER BY id
                """
            )
            return cur.fetchall()
    finally:
        release_connection(conn)


def purchase_item(user_id, item_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Блокируем баланс пользователя на время покупки.
            cur.execute(
                """
                SELECT pm_balance
                FROM users
                WHERE id = %s
                FOR UPDATE
                """,
                (user_id,),
            )
            user = cur.fetchone()

            if user is None:
                conn.rollback()
                return {"error": "user_not_found"}

            # Блокируем товар, чтобы его статус и цена
            # не изменились во время покупки.
            cur.execute(
                """
                SELECT id, name, price, item_type, equipment_slot
                FROM shop_items
                WHERE id = %s AND is_active = TRUE
                FOR UPDATE
                """,
                (item_id,),
            )
            item = cur.fetchone()

            if item is None:
                conn.rollback()
                return {"error": "item_not_found"}

            cur.execute(
                """
                SELECT id
                FROM user_items
                WHERE user_id = %s AND item_id = %s
                """,
                (user_id, item_id),
            )

            if cur.fetchone() is not None:
                conn.rollback()
                return {"error": "already_owned"}

            if user["pm_balance"] < item["price"]:
                conn.rollback()
                return {"error": "not_enough_money"}

            cur.execute(
                """
                UPDATE users
                SET pm_balance = pm_balance - %s
                WHERE id = %s
                RETURNING pm_balance
                """,
                (item["price"], user_id),
            )
            updated_user = cur.fetchone()

            cur.execute(
                """
                INSERT INTO user_items (user_id, item_id)
                VALUES (%s, %s)
                """,
                (user_id, item_id),
            )

        conn.commit()

        return {
            "item": item["name"],
            "spent": item["price"],
            "pm_balance": updated_user["pm_balance"],
        }

    except errors.UniqueViolation:
        conn.rollback()
        return {"error": "already_owned"}

    finally:
        release_connection(conn)


def get_inventory(user_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    shop_items.id,
                    shop_items.name,
                    shop_items.description,
                    shop_items.price,
                    shop_items.image_url,
                    shop_items.category,
                    shop_items.item_type,
                    shop_items.equipment_slot,
                    user_items.purchased_at,
                    user_equipment.slot AS equipped_slot
                FROM user_items
                JOIN shop_items
                    ON shop_items.id = user_items.item_id
                LEFT JOIN user_equipment
                    ON user_equipment.user_id = user_items.user_id
                   AND user_equipment.item_id = user_items.item_id
                WHERE user_items.user_id = %s
                ORDER BY user_items.purchased_at DESC
                """,
                (user_id,),
            )
            return cur.fetchall()
    finally:
        release_connection(conn)


def create_item(name, description, price, image_url):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO shop_items
                    (name, description, price, image_url)
                VALUES (%s, %s, %s, %s)
                RETURNING id, name, description, price,
                          image_url, is_active
                """,
                (name, description, price, image_url),
            )
            item = cur.fetchone()

        conn.commit()
        return item
    finally:
        release_connection(conn)


def update_item(item_id, updates):
    allowed_fields = {"name", "description", "price", "image_url"}

    fields = [
        field for field in updates
        if field in allowed_fields
    ]

    if not fields:
        return None

    set_query = ", ".join(
        f"{field} = %s" for field in fields
    )

    values = [updates[field] for field in fields]
    values.append(item_id)

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                f"""
                UPDATE shop_items
                SET {set_query}
                WHERE id = %s
                RETURNING id, name, description, price,
                          image_url, is_active
                """,
                values,
            )
            item = cur.fetchone()

        conn.commit()
        return item
    finally:
        release_connection(conn)


def change_item_status(item_id, is_active):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE shop_items
                SET is_active = %s
                WHERE id = %s
                RETURNING id, name, is_active
                """,
                (is_active, item_id),
            )
            item = cur.fetchone()

        conn.commit()
        return item
    finally:
        release_connection(conn)
