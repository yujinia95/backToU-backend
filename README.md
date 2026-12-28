# BackToU backend

## Database

We use [Alembic](https://alembic.sqlalchemy.org) to manage database changes.
Each migration is a numbered file in `alembic/versions/`. Each database tracks its own
revision.

### Before you start

Run all commands from the root of `backToU-backend`, the folder containing
`requirements.txt` and `alembic.ini`.

1. Start PostgreSQL.

2. Create a file named `.env` in the same folder, if you do not have one:

   ```
   DB_HOST=localhost
   DB_PORT=5432
   DB_USER=postgres
   DB_PASSWORD=
   DB_NAME=backtou
   JWT_SECRET_KEY=<any long random text>
   ```

   Use your own PostgreSQL username and password. Alembic does not run without
   `JWT_SECRET_KEY`, because it loads the same settings as the app. Never commit `.env`.

3. Activate your virtual environment. On macOS or Linux, if it is named `.venv`, run:

   ```bash
   source .venv/bin/activate
   ```

4. Install the dependencies, including Alembic. Do this on first setup and whenever
   `requirements.txt` changes.

   ```bash
   python -m pip install -r requirements.txt
   ```

Alembic uses the database settings in `.env`, but `psql`, `createdb`, and `pg_dump` do
not. Their commands below use example values. Replace `localhost`, `5432`, `postgres`,
and `backtou` with your `DB_HOST`, `DB_PORT`, `DB_USER`, and `DB_NAME`. Enter your
password if prompted.

Stop if a command fails. Check the error before running the next command.

### Which steps should I follow?

Choose one path for the database named in `.env`.

| Database state | What to do |
| --- | --- |
| The database does not exist yet. | Follow [A](#a-create-a-new-database). |
| The database exists and is empty. | Follow [B](#b-set-up-an-empty-database). |
| The database has all five BackToU tables and has never used Alembic. | Follow [C](#c-switch-an-existing-database-to-alembic) once. |
| Alembic already shows a revision such as `0001` or `0002`. | Skip A to C. Go to [After each pull](#after-each-pull). |

If the database exists and you are unsure, list its tables and check its revision:

```bash
psql -h localhost -p 5432 -U postgres -d backtou -c '\dt'
alembic current
```

The five BackToU tables are `users`, `items`, `item_photos`, `conversations`, and
`messages`. If `alembic current` shows no revision, the database may still have tables.
If only some tables exist or the results are unclear, stop and ask the team.

### A. Create a new database

```bash
createdb -h localhost -p 5432 -U postgres backtou
```

Then continue with B.

### B. Set up an empty database

```bash
alembic upgrade head
```

Alembic creates the tables and applies all later migrations. Your database is ready.
Do not run the old `schema.sql` file.

### C. Switch an existing database to Alembic

Use these steps once, only for a database with all five tables that has never used
Alembic. They keep your data.

1. Back up your database. This saves a copy in your home folder.

   ```bash
   pg_dump -h localhost -p 5432 -U postgres -d backtou -f ~/backtou_backup.sql
   ```

2. Run the SQL script from before Alembic. It lowercases email addresses and adds a time
   zone to saved times. It reads existing times as Vancouver time. If that is wrong for
   your data, stop and ask the team first.

   ```bash
   psql -h localhost -p 5432 -U postgres -d backtou -v ON_ERROR_STOP=1 -f migrations/001_lowercase_emails_and_time_zones.sql
   ```

3. Check whether the database is ready for migration `0001`. This only reads it.

   ```bash
   python -m scripts.check_database
   ```

   Continue only if it prints `OK`. Otherwise, share the output with the team, without
   any email addresses or passwords.

4. Record `0001` as applied. That migration creates the five tables you already have, so
   this command marks it as done without running it.

   ```bash
   alembic stamp 0001
   ```

5. Apply the remaining migrations.

   ```bash
   alembic upgrade head
   ```

### After each pull

Once setup is complete, run this after each `git pull`:

```bash
alembic upgrade head
alembic current
```

The first command applies the migrations you do not have yet. The second shows your
revision, which should end with `(head)`.

Do not run `alembic stamp 0001` again. It would set your revision back, and the next
upgrade would fail.

### Create a migration for a new database change

Skip this section if you are only setting up or updating your local database.

1. Update your branch with the latest changes from `main`. Then see the latest revision:

   ```bash
   alembic heads
   ```

   If it shows more than one, check with the team.

2. Take the next four-digit number. For example, `0002` is followed by `0003`, then
   `0004`. Check open pull requests and tell the team your number, so two people do not
   use the same one.

3. Create the migration. This example assumes the latest revision is `0002`. Replace
   `0003` and the description with your own.

   ```bash
   alembic revision --rev-id 0003 -m "Add phone number to users"
   ```

4. In the new file under `alembic/versions/`, write the SQL for your change in
   `upgrade()` and the steps to undo it in `downgrade()`. See
   `0002_add_conversation_last_read_ids.py` for an example.

5. Run `alembic upgrade head`, check your change, and commit the migration file.

Never edit a merged migration. Databases that have already applied it will skip your
edits. Create a new migration instead.
