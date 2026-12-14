from app.repositories import post_repository


class PostError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def get_posts(season, query, limit, offset, sort):
    if sort not in ("oldest", "newest"):
        raise PostError(422, "sort must be oldest or newest")

    if not 1 <= limit <= 100 or offset < 0:
        raise PostError(
            422,
            "Limit must be between 1 and 100. offset must be 0 or greater",
        )

    return post_repository.get_posts(
        season,
        query,
        limit,
        offset,
        sort,
    )


def get_post(post_id):
    post = post_repository.get_post_by_id(post_id)

    if post is None:
        raise PostError(404, "Post not found")

    return post


def create_post(data, user):
    title = data.title.strip()
    body = data.body.strip()

    if not title or not body:
        raise PostError(422, "title or body are required")

    if not post_repository.topic_exists(data.topic_id):
        raise PostError(404, "Topic not found")

    return post_repository.create_post(
        user["id"],
        data.topic_id,
        title,
        body,
        data.image_url,
        data.video_url,
        data.is_spoiler,
    )


def update_post(post_id, data, user):
    title = data.title.strip()

    if not title:
        raise PostError(422, "Title is required")

    post = post_repository.get_post_author(post_id)

    if post is None:
        raise PostError(404, "Post not found")

    if post["author_id"] != user["id"]:
        raise PostError(403, "Another user's post cannot be edited")

    return post_repository.update_post_title(post_id, title)


def delete_post(post_id, user):
    post = post_repository.get_post_author(post_id)

    if post is None:
        raise PostError(404, "Post not found")

    if (
        user["role"] not in ("moderator", "admin")
        and post["author_id"] != user["id"]
    ):
        raise PostError(403, "You cannot delete this post")

    return post_repository.delete_post(post_id)


def save_reaction(post_id, reaction, user):
    if not post_repository.post_exists(post_id):
        raise PostError(404, "Post not found")

    return post_repository.save_reaction(
        user["id"],
        post_id,
        reaction,
    )


def get_reactions(post_id):
    if not post_repository.post_exists(post_id):
        raise PostError(404, "Post not found")

    return post_repository.get_reactions(post_id)


def moderate_post(post_id, data, user):
    if user["role"] not in ("moderator", "admin"):
        raise PostError(403, "Only moderator can do this")

    reason = data.reason.strip()

    if not reason:
        raise PostError(422, "Reason is required")

    post = post_repository.moderate_post(
        post_id,
        user["id"],
        data.action,
        reason,
    )

    if post is None:
        raise PostError(404, "Post not found")

    return {
        "message": "Moderator action completed",
        "post": post,
        "action": data.action,
        "reason": reason,
    }
