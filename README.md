# BackToU backend

BackToU helps people report lost and found items and contact each other.

## Database

Setting up for the first time, or never used Alembic here? Follow the [database setup guide](docs/database.md) first. You only do this once.

Once setup is complete, run these commands after each `git pull` from the `backToU-backend` root, with your virtual environment active.

```bash
python -m pip install -r requirements.txt
alembic upgrade head
```

Changing the database schema? See [Create a migration](docs/database.md#create-a-migration).
