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

Текущий backend не имеет endpoints внешности/экипировки и публичного профиля; этих роутеров нет в запущенном backend, пока пользователь не внедрит handoff. Магазинные endpoints уже существуют: покупка блокирует строку пользователя, проверяет повторную покупку и ПМ и записывает `user_items` в одной транзакции; текущие JSON-ответы магазина пока не содержат метаданные экипировки/слота. Также пока нет API состояния кликера, задач или достижений. UI не использует несуществующий `/me`.

## Предлагаемые endpoints

### Профиль и бесплатные аватарки

- `PUT /me/profile` `{ "avatar_id":"avatar-01", "bio":"..." }` → `{ id, username, bio, avatar_id }`. Сервер проверяет `avatar_id` по allowlist `backend/app/data/avatars.json`; выбор бесплатный, без операций с ПМ.
- `GET /users/{username}/public-profile` → `{ username, bio, role, avatar_id, public_stats, base_skin, equipped }`. Выбирать только публичные поля; не возвращать `password_hash`, session tokens или внутренний `id`.
- Статистика включает видимые публикации и завершённые викторины; приватные записи и скрытые публикации не включать.
- Для отображения аватарок в существующих ленте/комментариях постепенно добавить публичное поле `author_avatar_id` в ответы `GET /posts`, `GET /posts/{id}/comments` и связанные списки. Не возвращать URL, присланные произвольным пользователем; фронтенд формирует путь из allowlist ID.

Список файлов Python и схема JSON аватаров лежат в `handoff/backend/app/` и предназначены для ручного переноса. Текущий UI хранит выбор локально только до появления этих маршрутов.

### Персональный образ и экипировка

- `GET /appearance/me` → `{ base_skin: { model_type, colors, skin_texture_base64, updated_at }, equipped: [{ slot, item_id, name, description, image_url, category }] }`. Если пользователь ещё не сохранял настройки, сервер возвращает бесплатные defaults и пустую экипировку.
- `PUT /appearance/me` тело `{ "base_skin": { "model_type":"classic|slim", "colors":{"skin":"#e6bb93","hair":"#e6ddc3","outfit":"#eee8db","detail":"#e8b94e","eyes":"#55ad63"}, "skin_texture_base64": "...", "clear_skin_texture": false } }` → `{ base_skin: ... }`. Поле текстуры необязательно: Base64 PNG, 64×64, до 90 KiB бинарных данных. Не передавай `clear_skin_texture` для сохранения; при явном `true` ранее сохранённая текстура удаляется (поле становится NULL). Бесплатный базовый скин никогда не покупается.
- `PUT /appearance/me/equipment/{slot}` тело `{ item_id }` → экипировать принадлежащий косметический товар. Повторное назначение слота заменяет старое.
- `DELETE /appearance/me/equipment/{slot}` → снять предмет.
- `GET /users/{username}/public-profile` → публичные `username`, `bio`, `base_skin`, `equipped`, `public_stats`, `achievements`. Никогда не возвращать учётные данные/сессии.

Слоты: `hat`, `hair`, `outfit`, `face`, `shoes`, `back`, `jewelry`, `special`. Сервер проверяет принадлежность предмета через `user_items`, тип `cosmetic` и `shop_items.equipment_slot`. PUT того же слота атомарно заменяет экипированный item_id; DELETE снимает только запись `user_equipment`, владение остаётся в `user_items`. Сервер проверяет конфликты слотов.

### Магазин и инвентарь

- `GET /shop/items?category=&owned=false` → `{ items: [{ id, name, description, image_url, category, item_type, equipment_slot, price, owned }] }`. По умолчанию только доступные предметы (фронтенд также исключает owned, если текущая реализация возвращает общий каталог).
- `GET /shop/inventory?category=` → `{ items: [{ id, name, description, image_url, category, item_type, equipment_slot, purchased_at, equipped_slot }] }`.
- `POST /shop/items/{item_id}/purchase` → атомарно `{ message, item, pm_balance }`; `409` при повторной покупке уникальной косметики.

Совместимость: существующий `/shop/items` и `/shop/inventory` должны сохранить текущие поля ответа; новые `category`, `item_type`, `equipment_slot`, `equipped_slot` добавляются обратно совместимо. Полные версии `shop_repository.py` и `shop_service.py` подготовлены в handoff. Серверная покупка уже блокирует строку пользователя, проверяет повторное владение и баланс и записывает списание и `user_items` в транзакции. Этот код не должен заменяться frontend-проверкой.

### Кликер

- `GET /clicker/state` → `{ health, total_clicks, mood, pm_balance, updated_at }`.
- `POST /clicker/click` → атомарно уменьшает здоровье на 1 (нижняя граница 0), увеличивает `total_clicks` и ПМ на 1; возвращает состояние целиком. Повторные параллельные запросы сериализуются блокировкой строки пользователя.
- `POST /clicker/recover` — только если выбранное правило восстановления будет серверным; тело не принимает произвольное здоровье от клиента.

### Игровые экраны

Задания и достижения пока не имеют таблиц/правил. Предлагаемые `GET /tasks`, `GET /achievements`, `GET /users/{username}/public-profile` нельзя считать реализованными, пока не согласована модель выдачи и проверки прогресса.

## Контракты викторин и опросов

Текущие каталоги подключены. Расширения редактора/прохождения формы из большой итерации (типы вопросов, версии викторин, последовательные формы опроса, черновики и аналитика) требуют отдельных endpoints и миграций; фронтенд не подделывает их состояние.
