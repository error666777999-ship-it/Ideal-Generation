# SQL handoff — development

Только ветка Neon `development`, база `ideal_generation`, схема `public`. На момент аудита выполнено только чтение. Фактические исходные сущности: `users(id, pm_balance, ...)`, `shop_items(id, name, description, price, image_url, is_active, ...)`, `user_items(id, user_id, item_id, purchased_at)`, `user_skins(id, user_id, name, image_url, model_type, is_active, created_at)`.

## Выполненная additive migration 0001

Миграция сохранена в `backend/migrations/0001_generation_personalization.sql` и применена атомарно в Neon `development / ideal_generation`. Она не удаляла и не переписывала существующие строки.

```sql
BEGIN;

ALTER TABLE public.shop_items
  ADD COLUMN IF NOT EXISTS category text NOT NULL DEFAULT 'special',
  ADD COLUMN IF NOT EXISTS item_type text NOT NULL DEFAULT 'cosmetic',
  ADD COLUMN IF NOT EXISTS equipment_slot text;

CREATE TABLE IF NOT EXISTS public.player_appearance (
  user_id integer PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
  model_type varchar NOT NULL DEFAULT 'classic'
    CHECK (model_type IN ('classic', 'slim')),
  colors jsonb NOT NULL DEFAULT '{"skin":"#e6bb93","hair":"#e6ddc3","outfit":"#eee8db","detail":"#e8b94e"}'::jsonb,
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS public.user_equipment (
  user_id integer NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
  slot text NOT NULL CHECK (slot IN ('hat','hair','outfit','face','shoes','back','jewelry','special')),
  item_id integer NOT NULL REFERENCES public.shop_items(id) ON DELETE RESTRICT,
  equipped_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, slot),
  UNIQUE (user_id, item_id)
);

CREATE INDEX IF NOT EXISTS shop_items_category_active_idx
  ON public.shop_items(category, id) WHERE is_active = true;
CREATE INDEX IF NOT EXISTS user_items_item_user_idx
  ON public.user_items(item_id, user_id);

CREATE TABLE IF NOT EXISTS public.clicker_state (
  user_id integer PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
  health smallint NOT NULL DEFAULT 100 CHECK (health BETWEEN 0 AND 100),
  total_clicks bigint NOT NULL DEFAULT 0 CHECK (total_clicks >= 0),
  updated_at timestamptz NOT NULL DEFAULT now()
);

COMMIT;
```

## Backfill and validation

- Existing `shop_items` receive defaults (`special`, `cosmetic`); no purchase/inventory rows change.
- `player_appearance` and `clicker_state` are created lazily on first authenticated read, so no fake accounts/data are inserted.
- Before enabling equipment endpoints, validate that every `user_equipment` row joins to `user_items` for the same user and that `shop_items.item_type='cosmetic'` and `equipment_slot=slot`.
- The database cannot express that cross-table ownership invariant with the proposed simple FK. Enforce it transactionally in the repository; consider a trigger only if future operational needs justify it.
- Bootstrap `shop_items` categories and actual catalog assets require a reviewed content mapping. Do not infer category from names or create fictional records.
- Post-migration verification: `users=6`, `user_items=5`, `shop_items=4`; new tables `player_appearance`, `user_equipment`, `clicker_state` each contain 0 rows. Constraints/indexes were re-read from Neon and match the migration. `main` remains untouched.

## Выполненная additive migration 0002

`backend/migrations/0002_user_avatar.sql` добавляет `users.avatar_id text NOT NULL DEFAULT 'avatar-01'`. Применена только в `development`; все существующие аккаунты получают бесплатный дефолтный avatar ID без изменения их пароля, роли, баланса или профиля.

## Additive migration 0003 — стандартная текстура скина

Применена только в Neon `students / development / ideal_generation / public`, проект `old-base-27428410`, ветка `br-divine-thunder-arcllo0y`.

```sql
BEGIN;
ALTER TABLE public.player_appearance
  ADD COLUMN IF NOT EXISTS skin_texture bytea;
COMMIT;
```

Проверка после миграции подтвердила колонку `skin_texture`, тип `bytea`, nullable `YES`; в `player_appearance` было 0 строк. Это добавление nullable-поля: строки, пользовательские данные и main не изменялись. Python handoff валидирует сигнатуру PNG, IHDR и размер 64×64 до 90 KiB; фронтенд проверяет PNG и размер изображения перед показом. Структурная миграция также записана в `backend/migrations/0003_player_skin_texture.sql`.

Фактическая проверка каталога после миграции: `users=6`, `user_items=5`, `shop_items=4`, `user_equipment=0`, `player_appearance=0`. Все 4 `shop_items` имеют `category='special'`, `item_type='cosmetic'`, `equipment_slot IS NULL`; в каталоге есть тестовые/заглушечные записи (`Тестовый предмет`, `string`, `4`), активны 3 из 4. Значения и пользовательские данные не менялись. Сейчас ни один товар нельзя надеть из-за пустого слота, а категории/описания каталога требуют ручного наполнения реальными товарами. Покупка использует существующий shop API и серверную проверку баланса.
