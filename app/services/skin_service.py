from app.repositories import skin_repository


def create_skin(data, user):
    return skin_repository.create_skin(
        user_id=user["id"],
        name=data.name,
        image_url=data.image_url,
        model_type=data.model_type,
    )


def get_skins(user):
    return {
        "skins": skin_repository.get_user_skins(user["id"])
    }