from app.repositories import skin_repository


def create_skin(data, user):
    return skin_repository.create_skin(
        user_id=user["id"],
        name=data.name,
        image_url=data.image_url,
        model_type=data.model_type,
    )

    
class SkinError(Exception):
    def __init__(self, status_code, detail):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)

def create_skin(data,user):
    return skin_repository.create_skin(
        user_id = user["id"],
        name = data.name,
        image_url = data.image_url,
        model_type = data.model_type,
    )

def get_skins(user):
    return {
        "skins": skin_repository.get_user_skins(user["id"])
    }

def activate_skin(skin_id, user):
    skin = skin_repository.activate_skin(
        user_id = user["id"],
        skin_id=skin_id,
    )
    
    if skin is None:
        raise SkinError(404,"Skin not found")
    return{
        "message":"Skin activated successfully",
        "skin":skin,
    }