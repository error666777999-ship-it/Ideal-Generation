from app.repositories import poll_repository


class PollError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def create_poll(data, user):
    title = data.title.strip()
    question = data.question.strip()
    options = [
        option.strip()
        for option in data.options
       ]
    if not title or not question:
        raise PollError(422,"Title and question are required")
    if any(not option for option in options):
        raise PollError(422, "Options cannot be empty")
    normalized = [
        option.casefold()
        for option in options
    ]
    if len(set(normalized)) !=len(normalized):
        raise PollError(422,"Duplicate options")
    return poll_repository.create_poll(
        user["id"],
        title,
        question,
        data.allow_multiple,
        data.allow_change,
        options,
        data.expires_at,
    )

def get_polls(limit,offset):
    if not 1 <=limit <= 100 or offset <0:
        raise PollError(422,"Invalid pagination")
    return poll_repository.get_polls(limit,offset)
    
    

def vote_poll(poll_id: int, data, user):
    option_ids = data.option_ids

    if len(set(option_ids)) != len(option_ids):
        raise PollError(422, "Duplicate options are not allowed")

    poll = poll_repository.get_poll(poll_id)

    if poll is None:
        raise PollError(404, "Poll not found")

    if not poll["allow_multiple"] and len(option_ids) > 1:
        raise PollError(422, "Only one option can be selected")

    valid_options = poll_repository.get_poll_options(
        poll_id,
        option_ids,
    )

    if len(valid_options) != len(option_ids):
        raise PollError(
            422,
            "One or more options do not belong to this poll",
        )

    previous_votes = poll_repository.get_user_votes(
        poll_id,
        user["id"],
    )

    if previous_votes and not poll["allow_change"]:
        raise PollError(409, "You have already voted")

    poll_repository.save_votes(
        poll_id,
        user["id"],
        option_ids,
        replace=bool(previous_votes),
    )

    return {
        "message": "Vote submitted successfully",
        "poll_id": poll_id,
        "selected_options": option_ids,
    }


def get_poll_results(poll_id: int):
    poll = poll_repository.get_poll(poll_id)

    if poll is None:
        raise PollError(404, "Poll not found")

    return poll_repository.get_poll_results(poll_id)
