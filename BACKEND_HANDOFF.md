# Backend handoff — альтернативный интерфейс и персонализация

Статус: проект API-контракта для отдельной реализации. Backend этого репозитория не изменён. Целевая БД: Neon `students / development / ideal_generation / public`.

## Текущая архитектура

FastAPI разделяет HTTP-обработчики, сервисы, Pydantic-схемы и SQL-репозитории: `backend/app/routers/`, `services/`, `schemas/`, `repositories/`. Подключение к PostgreSQL — `backend/app/db/database.py`; аутентификация — `backend/app/core/dependencies.py`. Для новых endpoints придерживаться этой структуры и использовать `get_current_user`.

## Подготовленные полные модули

- `handoff/backend/app/routers/appearance.py` → скопировать в `backend/app/routers/appearance.py`
- `handoff/backend/app/services/appearance_service.py` → скопировать в `backend/app/services/appearance_service.py`
- `handoff/backend/app/schemas/appearance.py` → скопировать в `backend/app/schemas/appearance.py`
- `handoff/backend/app/repositories/appearance_repository.py` → скопировать в `backend/app/repositories/appearance_repository.py`
- `handoff/backend/app/routers/profile.py` → скопировать в `backend/app/routers/profile.py`
- `handoff/backend/app/services/profile_service.py` → скопировать в `backend/app/services/profile_service.py`
- `handoff/backend/app/schemas/profile.py` → скопировать в `backend/app/schemas/profile.py`
- `handoff/backend/app/repositories/profile_repository.py` → скопировать в `backend/app/repositories/profile_repository.py`
- `handoff/backend/app/data/avatars.json` → скопировать в `backend/app/data/avatars.json`
- `handoff/backend/app/routers/clicker.py` → полная замена `backend/app/routers/clicker.py`
- `handoff/backend/app/services/clicker_service.py` → полная замена `backend/app/services/clicker_service.py`
- `handoff/backend/app/repositories/clicker_repository.py` → полная замена `backend/app/repositories/clicker_repository.py`
- `backend/app/routers/tasks.py`, `services/tasks_service.py`, `schemas/tasks.py`, `repositories/tasks_repository.py` — после определения модели заданий.
- `backend/app/routers/achievements.py`, `services/achievements_service.py`, `schemas/achievements.py`, `repositories/achievements_repository.py` — после утверждения правил выдачи.
- Регистрация routers в `backend/app/main.py`.

## Ответственность и правила

1. Основной бесплатный скин — персональные настройки в `player_appearance`, создаваемые лениво с дефолтами. Клиент не может устанавливать цену/награду.
2. Дополнительный предмет можно экипировать только при наличии строки `user_items` и соответствующего активного `shop_items` с типом `cosmetic`.
3. Один слот — не более одного экипированного предмета. Снятие экипировки не удаляет владение.
4. Покупка выполняется одной транзакцией: блокировка строки пользователя, проверка цены/баланса, вставка владения, списание ПМ. UNIQUE конфликт трактуется как уже куплено; повторное списание запрещено.
5. Расходуемые предметы/бустеры должны получить отдельную количественную модель и согласованные правила до включения в каталог. Их нельзя помещать в косметические слоты.
6. Публичный профиль возвращает только `username`, `bio`, настройки внешности, надетые предметы и явно публичные счётчики. Не выбирать `password_hash`, токены сессий или приватные поля.
7. Текущий `/clicker/click` начисляет ПМ. Нужен следующий API для загрузки/сохранения здоровья и прогресса; начисление и клик должны атомарно обновлять серверное состояние. До этого health на клиенте не объявляется сохранённым.

## Подключение

В `backend/app/main.py` после импорта остальных routers добавить:

```python
from app.routers import appearance
from app.routers import profile

app.include_router(appearance.router)
app.include_router(profile.router)
```

Clicker router уже включён в приложении; его handoff-версия сохраняет `POST /clicker/click` и добавляет `GET /clicker/state`.

Backend проекта не изменён. Подготовленные файлы — исходники для ручной передачи/интеграции. Проверьте их на staging после копирования. Восстановление здоровья и создание/изменение публичных профилей не реализованы этими модулями; UI не должен притворяться, что такие операции сохранены.
