from psycopg2.extras import RealDictCursor

from app.db.database import get_connection, release_connection


def get_post_author(post_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, author_id
                FROM posts
                WHERE id = %s
                """,
                (post_id,),
            )
            return cur.fetchone()

    finally:
        release_connection(conn)


def create_poll(post_id: int, allow_multiple: bool, allow_change: bool, options: list[str]):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO polls (post_id, allow_multiple, allow_change)
                VALUES (%s, %s, %s)
                RETURNING id, post_id, allow_multiple, allow_change, created_at
                """,
                (post_id, allow_multiple, allow_change),
            )

            poll = cur.fetchone()

            cur.executemany(
                """
                INSERT INTO poll_options (poll_id, option_text, position)
                VALUES (%s, %s, %s)
                """,
                [
                    (poll["id"], option, position)
                    for position, option in enumerate(options, start=1)
                ],
            )

        conn.commit()

        return {
            "poll": poll,
            "options": options,
        }

    finally:
        release_connection(conn)


def get_poll(poll_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, allow_multiple, allow_change
                FROM polls
                WHERE id = %s
                """,
                (poll_id,),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def get_poll_options(poll_id: int, option_ids: list[int]):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id
                FROM poll_options
                WHERE poll_id = %s
                  AND id = ANY(%s)
                """,
                (poll_id, option_ids),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)


def get_user_votes(poll_id: int, user_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT option_id
                FROM poll_votes
                WHERE poll_id = %s AND user_id = %s
                """,
                (poll_id, user_id),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)


def save_votes(poll_id: int, user_id: int, option_ids: list[int], replace: bool):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            if replace:
                cur.execute(
                    """
                    DELETE FROM poll_votes
                    WHERE poll_id = %s AND user_id = %s
                    """,
                    (poll_id, user_id),
                )

            cur.executemany(
                """
                INSERT INTO poll_votes (poll_id, option_id, user_id)
                VALUES (%s, %s, %s)
                """,
                [
                    (poll_id, option_id, user_id)
                    for option_id in option_ids
                ],
            )

        conn.commit()

    finally:
        release_connection(conn)


def get_poll_results(poll_id: int):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    po.id AS option_id,
                    po.option_text,
                    COUNT(pv.id) AS votes_count,
                    COUNT(DISTINCT pv.user_id) AS voters_count
                FROM poll_options po
                LEFT JOIN poll_votes pv
                    ON pv.option_id = po.id
                   AND pv.poll_id = po.poll_id
                WHERE po.poll_id = %s
                GROUP BY po.id, po.option_text, po.position
                ORDER BY po.position
                """,
                (poll_id,),
            )

            options = cur.fetchall()

            cur.execute(
                """
                SELECT COUNT(DISTINCT user_id) AS total_voters
                FROM poll_votes
                WHERE poll_id = %s
                """,
                (poll_id,),
            )

            total_voters = cur.fetchone()["total_voters"]

        total_votes = sum(option["votes_count"] for option in options)

        for option in options:
            if total_votes > 0:
                option["percentage"] = round(
                    option["votes_count"] / total_votes * 100,
                    2,
                )
            else:
                option["percentage"] = 0

        return {
            "poll_id": poll_id,
            "total_votes": total_votes,
            "total_voters": total_voters,
            "options": options,
        }

    finally:
        release_connection(conn)

def create_poll(
    author_id, title, question,
    allow_multiple, allow_change, options, expires_at,
):
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                insert into polls(
                    author_id, title, question,
                    allow_multiple, allow_change, expires_at                
                )
                values (%s,%s,%s,%s,%s,%s)
                returning *
                """,
                (
                    author_id, title, question,
                    allow_multiple, allow_change, options, expires_at,
                )
            )
            poll = cur.fetchone()
            cur.execute(
                """
                insert into poll_options(
                    poll_id,option_text, position
                )
                values (%s,%s,%s)
                """,
                [
                    (poll["id"], option, position)
                    for position, option in enumerate(options, 1)
                ],
            )
            
        conn.commit()
        return{
            "poll":poll,
            "option":options,
        }
    finally:
        release_connection(conn)
        
        
def get_polls(limit, offset):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    p.id,
                    p.title,
                    p.question,
                    p.allow_multiple,
                    p.allow_change,
                    p.is_active,
                    p.expires_at,
                    p.created_at,
                    u.username AS author,
                    COUNT(DISTINCT po.id) AS options_count,
                    COUNT(DISTINCT pv.user_id) AS voters_count
                FROM polls p
                JOIN users u ON u.id = p.author_id
                LEFT JOIN poll_options po ON po.poll_id = p.id
                LEFT JOIN poll_votes pv ON pv.poll_id = p.id
                GROUP BY p.id, u.username
                ORDER BY p.created_at DESC
                LIMIT %s OFFSET %s
                """,
                (limit, offset),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)