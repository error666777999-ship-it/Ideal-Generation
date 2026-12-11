from psycopg2.extras import RealDictCursor

from app.db.database import get_connection, release_connection


def get_posts(season, query, limit, offset, sort):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            order = "ASC" if sort == "oldest" else "DESC"

            cur.execute(
                f"""
                SELECT
                    posts.id,
                    posts.title,
                    posts.body,
                    posts.image_url,
                    posts.video_url,
                    posts.is_spoiler,
                    posts.created_at,
                    users.username AS author,
                    topics.title AS topic,
                    topics.season,
                    (
                        SELECT count(*)
                        FROM post_reactions
                        WHERE post_id = posts.id AND reaction = 1
                    ) AS likes,
                    (
                        SELECT count(*)
                        FROM post_reactions
                        WHERE post_id = posts.id AND reaction = -1
                    ) AS dislikes,
                    (
                        SELECT count(*)
                        FROM post_comments
                        WHERE post_id = posts.id
                    ) AS comments_count
                FROM posts
                JOIN users ON users.id = posts.author_id
                JOIN topics ON topics.id = posts.topic_id
                WHERE posts.is_hidden = FALSE
                  AND (%s::text IS NULL OR topics.season = %s)
                  AND (%s::text IS NULL OR posts.title ILIKE %s)
                ORDER BY posts.id {order}
                LIMIT %s OFFSET %s
                """,
                (
                    season,
                    season,
                    query,
                    f"%{query}%" if query is not None else None,
                    limit,
                    offset,
                ),
            )

            return cur.fetchall()

    finally:
        release_connection(conn)


def get_post_by_id(post_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    posts.id,
                    posts.title,
                    posts.body,
                    posts.image_url,
                    posts.video_url,
                    posts.is_spoiler,
                    posts.created_at,
                    users.username AS author,
                    topics.title AS topic,
                    topics.season
                FROM posts
                JOIN users ON users.id = posts.author_id
                JOIN topics ON topics.id = posts.topic_id
                WHERE posts.id = %s
                  AND posts.is_hidden = FALSE
                """,
                (post_id,),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def topic_exists(topic_id):
    conn = get_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM topics WHERE id = %s",
                (topic_id,),
            )
            return cur.fetchone() is not None

    finally:
        release_connection(conn)


def create_post(
    author_id,
    topic_id,
    title,
    body,
    image_url,
    video_url,
    is_spoiler,
):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO posts (
                    author_id,
                    topic_id,
                    title,
                    body,
                    image_url,
                    video_url,
                    is_spoiler
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                RETURNING
                    id, author_id, topic_id, title, body,
                    image_url, video_url, is_spoiler, created_at
                """,
                (
                    author_id,
                    topic_id,
                    title,
                    body,
                    image_url,
                    video_url,
                    is_spoiler,
                ),
            )

            post = cur.fetchone()

        conn.commit()
        return post

    finally:
        release_connection(conn)


def get_post_author(post_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                "SELECT author_id FROM posts WHERE id = %s",
                (post_id,),
            )
            return cur.fetchone()

    finally:
        release_connection(conn)


def update_post_title(post_id, title):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE posts
                SET title = %s
                WHERE id = %s
                RETURNING id, title, author_id
                """,
                (title, post_id),
            )

            post = cur.fetchone()

        conn.commit()
        return post

    finally:
        release_connection(conn)


def delete_post(post_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                DELETE FROM posts
                WHERE id = %s
                RETURNING id, title, author_id
                """,
                (post_id,),
            )

            post = cur.fetchone()

        conn.commit()
        return post

    finally:
        release_connection(conn)


def post_exists(post_id):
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


def save_reaction(user_id, post_id, reaction):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                INSERT INTO post_reactions (
                    user_id,
                    post_id,
                    reaction
                )
                VALUES (%s, %s, %s)
                ON CONFLICT (user_id, post_id)
                DO UPDATE SET reaction = EXCLUDED.reaction
                RETURNING user_id, post_id, reaction
                """,
                (user_id, post_id, reaction),
            )

            result = cur.fetchone()

        conn.commit()
        return result

    finally:
        release_connection(conn)


def get_reactions(post_id):
    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    count(*) FILTER (WHERE reaction = 1) AS likes,
                    count(*) FILTER (WHERE reaction = -1) AS dislikes
                FROM post_reactions
                WHERE post_id = %s
                """,
                (post_id,),
            )

            return cur.fetchone()

    finally:
        release_connection(conn)


def moderate_post(post_id, moderator_id, action, reason):
    is_hidden = action == "hide"

    conn = get_connection()

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                UPDATE posts
                SET is_hidden = %s
                WHERE id = %s
                RETURNING id, is_hidden
                """,
                (is_hidden, post_id),
            )

            post = cur.fetchone()

            if post is None:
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
                (moderator_id, "post", post_id, action, reason),
            )

        conn.commit()
        return post

    finally:
        release_connection(conn)
