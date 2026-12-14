from app.repositories import shop_repository


class ShopError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail


def get_items():
    return {
        "items": shop_repository.get_active_items()
    }


def purchase_item(item_id, user):
    result = shop_repository.purchase_item(user["id"], item_id)

    if "error" in result:
        errors = {
            "user_not_found": (404, "User not found"),
            "item_not_found": (404, "Item not found"),
            "already_owned": (409, "This item is already in your inventory"),
            "not_enough_money": (400, "Not enough PM"),
        }

        status_code, detail = errors[result["error"]]
        raise ShopError(status_code, detail)

    return {
        "message": "Покупка успешно совершена",
        **result,
    }


def get_inventory(user):
    return {
        "items": shop_repository.get_inventory(user["id"])
    }


def create_item(data, user):
    if user["role"] != "admin":
        raise ShopError(403, "Required role. Only role admin")

    item = shop_repository.create_item(
        name=data.name,
        description=data.description,
        price=data.price,
        image_url=data.image_url,
    )

    return {
        "message": "item created",
        "item": item,
    }


def update_item(item_id, data, user):
    if user["role"] != "admin":
        raise ShopError(403, "Required role. Only role admin")

    updates = data.model_dump(exclude_unset=True)

    if not updates:
        raise ShopError(400, "No fields specified for modification")

    if "name" in updates and updates["name"] is None:
        raise ShopError(400, "The name cannot be empty")

    if "price" in updates and updates["price"] is None:
        raise ShopError(400, "The price cannot be empty")

    if "name" in updates:
        updates["name"] = updates["name"].strip()

        if not updates["name"]:
            raise ShopError(400, "The name cannot be empty")

    item = shop_repository.update_item(item_id, updates)

    if item is None:
        raise ShopError(404, "Item not found")

    return {
        "message": "item updated",
        "item": item,
    }


def change_item_status(item_id, data, user):
    if user["role"] != "admin":
        raise ShopError(403, "Required role. Only role admin")

    item = shop_repository.change_item_status(
        item_id,
        data.is_active,
    )

    if item is None:
        raise ShopError(404, "Item not found")

    message = (
        "The product is now active"
        if data.is_active
        else "The product has been removed from sale"
    )

    return {
        "message": message,
        "item": item,
    }