-- Additive schema for the Generation alternate UI.
-- Target: Neon students / development / ideal_generation / public.
-- Existing user and inventory rows are intentionally untouched.
BEGIN;

ALTER TABLE public.shop_items
  ADD COLUMN IF NOT EXISTS category text NOT NULL DEFAULT 'special',
  ADD COLUMN IF NOT EXISTS item_type text NOT NULL DEFAULT 'cosmetic',
  ADD COLUMN IF NOT EXISTS equipment_slot text;

DO $$ BEGIN
  ALTER TABLE public.shop_items ADD CONSTRAINT shop_items_category_check
    CHECK (category IN ('hat','hair','outfit','face','shoes','back','jewelry','special'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN
  ALTER TABLE public.shop_items ADD CONSTRAINT shop_items_item_type_check
    CHECK (item_type IN ('cosmetic','booster','consumable'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
DO $$ BEGIN
  ALTER TABLE public.shop_items ADD CONSTRAINT shop_items_equipment_slot_check
    CHECK (equipment_slot IS NULL OR equipment_slot IN ('hat','hair','outfit','face','shoes','back','jewelry','special'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS public.player_appearance (
  user_id integer PRIMARY KEY REFERENCES public.users(id) ON DELETE CASCADE,
  model_type varchar NOT NULL DEFAULT 'classic'
    CHECK (model_type IN ('classic','slim')),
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
