# Database guide

BackToU uses [Alembic](https://alembic.sqlalchemy.org/) to manage PostgreSQL changes.
Each migration is a numbered file in `alembic/versions/`. Each database tracks its own revision.

## Before you start

Run all commands from the `backToU-backend` root, where `alembic.ini` and `requirements.txt` are.
Start PostgreSQL and set your database connection in `.env`.
Your `.env` also needs `JWT_SECRET_KEY`. Alembic does not run without it. Any long random text works on your own computer.

Activate your virtual environment and install the dependencies. On macOS or Linux with a `.venv` folder, run:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Alembic reads `.env`. For `psql`, `createdb`, and `pg_dump`, replace the examples with the same settings.

| Example | Setting in `.env` |
| --- | --- |
| `localhost` | `DB_HOST` |
| `5432` | `DB_PORT` |
| `postgres` | `DB_USER` |
| `backtou` | `DB_NAME` |

**Stop if a command fails.** Resolve the error before continuing.

## Choose one path

Run both commands to see what you have. An error here is fine if it matches the first row of the table.

```bash
alembic current
psql -h localhost -p 5432 -U postgres -d backtou -c '\dt'
```

| What you see | What to do |
| --- | --- |
| An error that says the database `does not exist` | Follow [A](#a-create-a-database), then B. |
| `alembic current` prints a number such as `0002` | Skip setup. Go to [After each pull](#after-each-pull). |
| Only `INFO` lines, and `Did not find any tables` | Follow [B](#b-set-up-an-empty-database). |
| Only `INFO` lines, and all five BackToU tables | Follow [C](#c-switch-an-existing-database-to-alembic) once. |

The five tables are `users`, `items`, `item_photos`, `conversations`, and `messages`.
If only some tables exist or you are unsure which path applies, stop and ask the team.

## A. Create a database

```bash
createdb -h localhost -p 5432 -U postgres backtou
```

Once the database exists, continue with B.

## B. Set up an empty database

```bash
alembic upgrade head
```

Alembic creates the tables and applies all later migrations. Setup is complete.
Skip C and do not run `schema.sql`.

## C. Switch an existing database to Alembic

Use this path **once** for a database created before Alembic. If `alembic current` already shows a revision, skip this section.

1. **Back up your data.** This saves a copy in your home folder.

   ```bash
   pg_dump -h localhost -p 5432 -U postgres -d backtou -f ~/backtou_backup.sql
   ```

2. Run the SQL script. It is safe to run again if you already did. It lowercases email addresses and treats timestamps without a time zone as Vancouver local time. If your data uses another time zone, ask the team before running it.

   ```bash
   psql -h localhost -p 5432 -U postgres -d backtou \
     -v ON_ERROR_STOP=1 \
     -f migrations/001_lowercase_emails_and_time_zones.sql
   ```

   If it fails, remove any email addresses from the error before sharing it with the team.

3. Check the database structure.

   ```bash
   python -m scripts.check_database
   ```

   **Continue only if it prints `OK`.** Otherwise, stop and share the output with the team.

4. If step 3 printed `OK`, you have all five tables. Migration `0001` creates those same tables, so mark it as applied instead of running it.

   ```bash
   alembic stamp 0001
   ```

5. Apply the remaining migrations and check the result.

   ```bash
   alembic upgrade head
   alembic current
   ```

   The latest revision should be marked `(head)`. Setup is complete.

## After each pull

```bash
python -m pip install -r requirements.txt
alembic upgrade head
```

Use `alembic current` to check your database revision.
Do not run `alembic stamp 0001` again. It sets your revision back, and the next upgrade fails.

## Create a migration

Only follow these steps when you change the database schema.

1. Update your branch with the latest changes from `main`. Run `alembic heads` to see the latest revision in your checkout. If you see multiple heads, check with the team.
2. Choose the next unused four-digit number. If the latest is `0002`, use `0003`. If the latest is `0003`, use `0004`. Check open PRs and tell the team your number, so two people do not use the same one.
3. Create the file. Replace `NUMBER` with the number from step 2, and `DESCRIPTION` with a short summary of your change.

   ```bash
   alembic revision --rev-id NUMBER -m "DESCRIPTION"
   ```

4. In the new file under `alembic/versions/`, write the change in `upgrade()` and how to undo it in `downgrade()`. See `0002_add_conversation_last_read_ids.py` for an example.
5. Run `alembic upgrade head`, verify the result, and commit the migration file.

**Never edit a merged migration.** Databases that already applied it will skip your edits. Create a new migration instead.
