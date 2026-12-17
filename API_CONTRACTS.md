# API contracts — generation UI

Целевая база: `students / development / ideal_generation / public`. Все приватные маршруты требуют `Authorization: Bearer <access_token>`. JSON-ошибки FastAPI сохраняют форму `{ "detail": "..." }`. ПМ — целое неотрицательное число. Коды: 401 без сессии, 403 нет прав, 404 отсутствующая сущность, 409 конфликт/повторная покупка, 422 невалидное тело.

## Используемые существующие API

| Метод и путь | Текущее применение UI |
|---|---|
| `GET /shop/items` | Каталог доступных серверных товаров |
| `GET /shop/inventory` | Купленные предметы пользователя |
| `POST /shop/items/{item_id}/purchase` | Покупка за ПМ; сервер остаётся источником баланса |
| `POST /clicker/click` | Начисление ПМ за клик |
| `GET /quizzes?limit=30&offset=0` | Каталог викторин |
| `GET /polls?limit=30&offset=0` | Каталог опросов |

Текущий backend не имеет `GET /me`, endpoints экипировки, состояния кликера, публичного профиля, задач или достижений. UI не использует несуществующий `/me`.

## Предлагаемые endpoints

### Профиль и бесплатные аватарки

- `PUT /me/profile` `{ "avatar_id":"avatar-01", "bio":"..." }` → `{ id, username, bio, avatar_id }`. Сервер проверяет `avatar_id` по allowlist `backend/app/data/avatars.json`; выбор бесплатный, без операций с ПМ.
- `GET /users/{username}/public-profile` → `{ username, bio, role, avatar_id, public_stats, base_skin, equipped }`. Выбирать только публичные поля; не возвращать `password_hash`, session tokens или внутренний `id`.
- Статистика включает видимые публикации и завершённые викторины; приватные записи и скрытые публикации не включать.
- Для отображения аватарок в существующих ленте/комментариях постепенно добавить публичное поле `author_avatar_id` в ответы `GET /posts`, `GET /posts/{id}/comments` и связанные списки. Не возвращать URL, присланные произвольным пользователем; фронтенд формирует путь из allowlist ID.

Список файлов Python и схема JSON аватаров лежат в `handoff/backend/app/` и предназначены для ручного переноса. Текущий UI хранит выбор локально только до появления этих маршрутов.

### Персональный образ и экипировка

- `GET /appearance/me` → `{ base_skin: { model_type, colors }, equipped: [{ slot, item_id, name, image_url }] }`
- `PUT /appearance/me` тело `{ base_skin: { model_type, colors } }` → сохранённый базовый образ. Бесплатный; только whitelist полей/цветов.
- `PUT /appearance/me/equipment/{slot}` тело `{ item_id }` → экипировать принадлежащий косметический товар. Повторное назначение слота заменяет старое.
- `DELETE /appearance/me/equipment/{slot}` → снять предмет.
- `GET /users/{username}/public-profile` → публичные `username`, `bio`, `base_skin`, `equipped`, `public_stats`, `achievements`. Никогда не возвращать учётные данные/сессии.

Слоты: `hat`, `hair`, `outfit`, `face`, `shoes`, `back`, `jewelry`, `special`. Сервер проверяет принадлежность предмета, категорию, слот и конфликтующие слоты.

### Магазин и инвентарь

- `GET /shop/items?category=&owned=false` → `{ items: [{ id, name, description, image_url, category, item_type, price, owned }] }`. По умолчанию только доступные предметы.
- `GET /shop/inventory?category=` → `{ items: [{ id, name, description, image_url, category, item_type, purchased_at, equipped_slot }] }`.
- `POST /shop/items/{item_id}/purchase` → атомарно `{ message, item, pm_balance }`; `409` при повторной покупке уникальной косметики.

Совместимость: существующий `/shop/items` и `/shop/inventory` должны сохранить текущие поля ответа; новые поля добавляются обратно совместимо. Точный текущий wrapper сверить с реализацией `shop_repository.py`/`shop_service.py` при внедрении.

### Кликер

- `GET /clicker/state` → `{ health, total_clicks, mood, pm_balance, updated_at }`.
- `POST /clicker/click` → атомарно уменьшает здоровье на 1 (нижняя граница 0), увеличивает `total_clicks` и ПМ на 1; возвращает состояние целиком. Повторные параллельные запросы сериализуются блокировкой строки пользователя.
- `POST /clicker/recover` — только если выбранное правило восстановления будет серверным; тело не принимает произвольное здоровье от клиента.

### Игровые экраны

Задания и достижения пока не имеют таблиц/правил. Предлагаемые `GET /tasks`, `GET /achievements`, `GET /users/{username}/public-profile` нельзя считать реализованными, пока не согласована модель выдачи и проверки прогресса.

## Контракты викторин и опросов

Текущие каталоги подключены. Расширения редактора/прохождения формы из большой итерации (типы вопросов, версии викторин, последовательные формы опроса, черновики и аналитика) требуют отдельных endpoints и миграций; фронтенд не подделывает их состояние.
