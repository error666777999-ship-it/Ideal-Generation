from hashlib import sha256
from secrets import token_urlsafe
from pwdlib import PasswordHash


password_hasher = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Хеширует пароль перед сохранением в БД."""
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Проверяет пароль по сохранённому хешу."""
    return password_hasher.verify(password, password_hash)


def create_token() -> str:
    """Создаёт случайный токен."""
    return token_urlsafe(32)


def hash_token(token: str) -> str:
    """Возвращает SHA-256 хеш токена."""
    return sha256(token.encode("utf-8")).hexdigest()