from app.repositories import comments_repository


class CommentError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


# Обычные комментарии к темам

def get_topic_comments(topic_id: int):
    return comments_repository.get_topic_comments(topic_id)


def create_topic_comment(topic_id: int, body: str):
    body = body.strip()

    if not body:
        raise CommentError(422, "Comment cannot be empty")

    comment = comments_repository.create_topic_comment(topic_id, body)

    if comment is None:
        raise CommentError(404, "Topic not found")

    return comment


def update_topic_comment(topic_id: int, comment_id: int, body: str):
    body = body.strip()

    if not body:
        raise CommentError(422, "Comment cannot be empty")

    comment = comments_repository.update_topic_comment(
        topic_id,
        comment_id,
        body,
    )

    if comment is None:
        raise CommentError(404, "Comment not found")

    return comment


def delete_topic_comment(topic_id: int, comment_id: int):
    comment = comments_repository.delete_topic_comment(
        topic_id,
        comment_id,
    )

    if comment is None:
        raise CommentError(404, "Comment not found")

    return comment


# Комментарии к публикациям

def get_post_comments(post_id: int, limit: int, offset: int, sort: str):
    if not 1 <= limit <= 100 or offset < 0:
        raise CommentError(
            422,
            "Limit must be between 1 and 100. offset must be 0 or greater",
        )

    if sort not in ("oldest", "newest"):
        raise CommentError(422, "sort must be oldest or newest")

    if not comments_repository.post_exists(post_id):
        raise CommentError(404, "Post not found")

    return comments_repository.get_post_comments(
        post_id,
        limit,
        offset,
        sort,
    )


def create_post_comment(post_id: int, body: str, user):
    body = body.strip()

    if not body:
        raise CommentError(422, "Comment cannot be empty")

    comment = comments_repository.create_post_comment(
        post_id,
        user["id"],
        body,
    )

    if comment is None:
        raise CommentError(404, "Post not found")

    return comment


def delete_post_comment(post_id: int, comment_id: int, user):
    comment = comments_repository.get_post_comment_author(
        post_id,
        comment_id,
    )

    if comment is None:
        raise CommentError(404, "Comment not found")

    if (
        user["role"] not in ("moderator", "admin")
        and comment["user_id"] != user["id"]
    ):
        raise CommentError(403, "You cannot delete this comment")

    return comments_repository.delete_post_comment(post_id, comment_id)


def update_post_comment(post_id: int, comment_id: int, body: str, user):
    body = body.strip()

    if not body:
        raise CommentError(422, "Comment cannot be empty")

    comment = comments_repository.get_post_comment_author(
        post_id,
        comment_id,
    )

    if comment is None:
        raise CommentError(404, "Comment not found")

    if (
        user["role"] not in ("moderator", "admin")
        and comment["user_id"] != user["id"]
    ):
        raise CommentError(403, "You cannot edit this comment")

    updated_comment = comments_repository.update_post_comment(
        post_id,
        comment_id,
        body,
    )

    if updated_comment is None:
        raise CommentError(404, "Comment not found")

    return updated_comment


def moderate_post_comment(
    post_id: int,
    comment_id: int,
    data,
    user,
):
    if user["role"] not in ("moderator", "admin"):
        raise CommentError(403, "Only moderator can do this")

    reason = data.reason.strip()

    if not reason:
        raise CommentError(422, "Reason is required")

    comment = comments_repository.moderate_post_comment(
        post_id,
        comment_id,
        user["id"],
        data.action,
        reason,
    )

    if comment is None:
        raise CommentError(404, "Comment not found")

    return {
        "message": "Moderator action completed",
        "comment": comment,
        "action": data.action,
        "reason": reason,
    }
