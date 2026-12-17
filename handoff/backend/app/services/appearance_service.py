from app.repositories import appearance_repository


class AppearanceError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail


def get_me(user: dict) -> dict:
    return appearance_repository.get_appearance(user["id"])


def update_base(user: dict, data) -> dict:
    return appearance_repository.save_base_skin(
        user["id"], data.model_type, data.colors, data.skin_texture_base64,
        data.clear_skin_texture
    )


def equip_item(user: dict, slot: str, item_id: int) -> dict:
    result = appearance_repository.equip(user["id"], slot, item_id)
    if result is None:
        raise AppearanceError(404, "User not found")
    if result.get("error") == "not_owned_or_incompatible":
        raise AppearanceError(422, "Item is not owned or does not fit this slot")
    return result


def remove_item(user: dict, slot: str) -> dict:
    if not appearance_repository.unequip(user["id"], slot):
        raise AppearanceError(404, "Nothing is equipped in this slot")
    return {"message": "Item removed", "slot": slot}
