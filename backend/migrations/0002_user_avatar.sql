-- Free, fixed avatar selection for every account.
-- Target: Neon students / development / ideal_generation / public.
BEGIN;
ALTER TABLE public.users
  ADD COLUMN IF NOT EXISTS avatar_id text NOT NULL DEFAULT 'avatar-01';
COMMIT;
