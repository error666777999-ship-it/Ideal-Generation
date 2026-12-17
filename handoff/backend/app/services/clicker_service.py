from app.repositories import clicker_repository


class ClickerError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


def state(user: dict) -> dict:
    result = clicker_repository.get_state(user["id"])
    if result is None:
        raise ClickerError(404, "User not found")
    return result


def click(user: dict) -> dict:
    result = clicker_repository.click(user["id"])
    if result is None:
        raise ClickerError(404, "User not found")
    if result.get("error") == "exhausted":
        raise ClickerError(409, "Sharon needs to recover before another click")
    return result
