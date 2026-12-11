from app.repositories import topic_repository


class TopicError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail


def get_topic(topic_id):
    topic = topic_repository.get_topic(topic_id)

    if topic is None:
        raise TopicError(404, "Topic not found")

    return topic


def get_topics(season, q, limit, offset, sort):
    if sort not in ("oldest", "newest"):
        raise TopicError(422, "Sort must be oldest or newest")

    if not 1 <= limit <= 100 or offset < 0:
        raise TopicError(
            422,
            "Limit must be between 1 and 100. offset must be 0 or greater",
        )

    topics = topic_repository.get_topics()

    if season is not None:
        selected_season = season.strip().casefold()
        topics = [
            topic for topic in topics
            if topic["season"].casefold() == selected_season
        ]

    if q:
        search_term = q.strip().casefold()
        topics = [
            topic for topic in topics
            if search_term in topic["title"].casefold()
        ]

    if sort == "newest":
        topics.reverse()

    return topics[offset:offset + limit]


def create_topic(data):
    season = data.season.strip()
    title = data.title.strip()
    description = data.description.strip()

    if not season or not title:
        raise TopicError(422, "Season or title are required")

    return topic_repository.create_topic(season, title, description)


def rename_topic(topic_id, data):
    title = data.title.strip()

    if not title:
        raise TopicError(422, "Title cannot be empty")

    topic = topic_repository.rename_topic(topic_id, title)

    if topic is None:
        raise TopicError(404, "Topic not found")

    return topic


def delete_topic(topic_id, user):
    if user["role"] not in ("moderator", "admin"):
        raise TopicError(403, "Only moderator and admin can delete topics")

    topic = topic_repository.delete_topic(topic_id)

    if topic == "has_posts":
        raise TopicError(
            409,
            "Cannot delete topic because it contains posts",
        )

    if topic is None:
        raise TopicError(404, "Topic not found")

    return topic