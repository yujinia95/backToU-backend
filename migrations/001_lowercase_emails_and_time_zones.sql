-- Updates an existing BackToU database to match schema.sql.
--
--   1. Emails are saved in lowercase, so capitals no longer make a new account.
--   2. Times are saved with their time zone. Existing times are read as Vancouver time.
--
-- It is all or nothing: if any step fails, nothing is changed. Safe to run twice.
-- Run it with:  psql -v ON_ERROR_STOP=1 -d <database> -f migrations/001_lowercase_emails_and_time_zones.sql

BEGIN;

-- Stop early when two accounts differ only by capitals. They need a person to decide.
DO $$
DECLARE
    duplicates TEXT;
BEGIN
    SELECT string_agg(emails, '; ') INTO duplicates
    FROM (
        SELECT string_agg(email, ', ' ORDER BY id) AS emails
        FROM users
        GROUP BY lower(email)
        HAVING count(*) > 1
    ) AS d;

    IF duplicates IS NOT NULL THEN
        RAISE EXCEPTION 'These accounts differ only by capital letters: %. Rename or remove one of each, then run this again.', duplicates;
    END IF;
END $$;

UPDATE users SET email = lower(email) WHERE email <> lower(email);

ALTER TABLE users DROP CONSTRAINT IF EXISTS users_email_lowercase;
ALTER TABLE users ADD CONSTRAINT users_email_lowercase CHECK (email = lower(email));

-- Only columns that still have no time zone are converted, so a second run changes nothing.
DO $$
DECLARE
    col RECORD;
BEGIN
    FOR col IN
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND data_type = 'timestamp without time zone'
          AND (table_name, column_name) IN (
              ('users', 'created_at'),
              ('items', 'created_at'),
              ('items', 'returned_at'),
              ('items', 'deleted_at'),
              ('item_photos', 'updated_at'),
              ('conversations', 'created_at'),
              ('messages', 'created_at')
          )
    LOOP
        EXECUTE format(
            'ALTER TABLE %I ALTER COLUMN %I TYPE TIMESTAMPTZ USING %I AT TIME ZONE %L',
            col.table_name, col.column_name, col.column_name, 'America/Vancouver'
        );
    END LOOP;
END $$;

COMMIT;
