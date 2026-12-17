-- Optional user-provided vanilla 64x64 PNG skin texture.
-- Existing appearance rows remain valid and use the built-in free model.
BEGIN;
ALTER TABLE public.player_appearance
  ADD COLUMN IF NOT EXISTS skin_texture bytea;
COMMIT;
