from app.repositories import clicker_repository


def click_sharon(user):
    result = clicker_repository.add_pm(user["id"])

    if result is None:
        raise ValueError("User not found")

    return {
        "message": "Шерон на ПМ",
        "pm_balance": result["pm_balance"],
    }