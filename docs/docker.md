# BackToU: Docker guide and deployment architecture

For **Hoonji and Jade**. You don't need any Docker experience. Keep this file open and let Claude help you with each step.

- **Part 1** explains where the app will run, so you and Claude have the full picture.
- **Part 2** is the work: put the backend in Docker.

Yujin builds the AWS side. You don't need an AWS login for anything here.

## Paste this into Claude first

Attach this file, or save it as `docs/docker.md` in the backend repo, then paste:

```text
Read the BackToU Docker guide (docs/docker.md) before doing anything. Help me do Part 2, one step at a time.

Rules:
- I am new to Docker. Explain each step simply and tell me what I should see.
- Use the three files in the guide exactly as written. Explain before you change one.
- Follow the architecture in Part 1. Do not add Redis, Nginx, Kubernetes, RDS or a load balancer.
- Keep exactly one uvicorn worker. Chat keeps its connections in memory.
- Never put real passwords or keys in a file that goes to GitHub, and never ask me to paste them here.
- Do not create or change anything in AWS. Yujin does that.
- Work on a branch and open a pull request. Do not push to main.
```

---

# Part 1. Deployment architecture

```
User
 |
CloudFront (one address, HTTPS)
 |-- /         -> S3: website files (frontend)
 |-- /api/*    -> EC2 server, port 8000: FastAPI
 |-- /ws/*     -> EC2 server, port 8000: chat (WebSocket)

EC2 server (t4g.micro, ARM chip, 1 GB memory), running Docker:
 |-- FastAPI container, one worker
 |-- PostgreSQL container, not open to the internet
```

| Part | What we use | Why |
|---|---|---|
| Frontend | S3 + CloudFront | It is only HTML, CSS and JavaScript, so it needs no server and **no Docker** |
| Backend | FastAPI in Docker on one EC2 server | Cheapest setup that can run our chat |
| Database | PostgreSQL in Docker on the same server | A managed database (RDS) would about double the cost |
| Chat | WebSocket, kept in memory | Works because there is only one server and one worker |
| HTTPS | CloudFront | No Nginx or Cloudflare needed |
| Photos | In PostgreSQL for now, S3 later | Moving them is a separate task |
| Deploys | GitHub Actions, later | Will build the image and send it to the server |

**What this means for the Docker files:**

- The image must run on **ARM** (64-bit), because the server has an ARM chip. The official Python and PostgreSQL images support it.
- Settings come from **environment variables**, never from a file inside the image. The server will use its own passwords.
- The backend listens on **port 8000**.
- Keep the image small and simple. The server only has 1 GB of memory.

**Not part of this plan:** a second server, Redis, Nginx, a load balancer, RDS. We add them only if we outgrow one server.

---

# Part 2. Put the backend in Docker

**Goal:** one command starts the backend and a fresh database on your computer. **One person does this**, and the other reviews the pull request.

| Word | Meaning |
|---|---|
| Image | The packed app. Like a zip file that can run. |
| Container | An image that is running. |
| `Dockerfile` | The recipe for building the image. |
| Docker Compose | Starts several containers together (our app and the database). |

### Step 0. Install Docker

1. Install **Docker Desktop** from docker.com and open it. On a Mac, pick Apple Silicon for M1 or newer, and Intel for older Macs.
2. Check that both of these print a version number:

   ```bash
   docker --version
   docker compose version
   ```

### Step 1. Make a branch

```bash
git switch main
git pull
git switch -c feat/docker
```

### Step 2. Create three files in the main backend folder

**`Dockerfile`**

```dockerfile
# Recipe for packing the BackToU backend.
FROM python:3.13-slim

# Print logs straight away, and don't write .pyc files.
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install packages first. Docker reuses this step until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app

# Run as a normal user instead of root.
RUN useradd --system --no-create-home appuser
USER appuser

EXPOSE 8000

# Keep one worker. Chat keeps its open connections in memory, so a second
# worker would split people in the same chat apart.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

**`.dockerignore`**

```text
# Never pack secrets or database backups.
.env
.env.*
*.sql

# Not needed to run the app.
.git
.github
.DS_Store
venv
.venv
**/__pycache__
**/*.pyc
.pytest_cache
tests
docs
scripts
migrations
deploy
```

**`docker-compose.yml`**

```yaml
# Runs the backend and a database on your own computer.
# These passwords are only for local testing. Never use them on the server.

x-backend: &backend
  build: .
  environment: &backend-env
    DB_HOST: db
    DB_PORT: "5432"
    DB_USER: backtou
    DB_PASSWORD: local-only-password
    DB_NAME: backtou
    JWT_SECRET_KEY: local-only-secret-key-at-least-32-characters

services:
  db:
    image: postgres:17
    environment:
      POSTGRES_USER: backtou
      POSTGRES_PASSWORD: local-only-password
      POSTGRES_DB: backtou
    volumes:
      - db-data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U backtou -d backtou -h 127.0.0.1"]
      interval: 3s
      timeout: 3s
      retries: 20

  # Creates or updates the tables, then stops.
  migrate:
    <<: *backend
    command: ["alembic", "upgrade", "head"]
    depends_on:
      db:
        condition: service_healthy

  api:
    <<: *backend
    ports:
      - "8000:8000"
    depends_on:
      migrate:
        condition: service_completed_successfully

volumes:
  db-data:
```

### Step 3. Start it

If the backend is already running with `python run.py`, stop it first. Both use port 8000.

```bash
docker compose up --build
```

The first time takes a few minutes. It is ready when you see `Uvicorn running on http://0.0.0.0:8000`. The `migrate` container stopping with `exited with code 0` is normal: it creates the tables and finishes.

### Step 4. Check it

1. Open http://localhost:8000/health. You should see `{"status":"ok"}`.
2. Run the frontend the way you normally do, on port 5500.
3. Sign up, post an item with a photo, and send a chat message between two accounts (use a private window for the second one).

The database starts empty and is separate from your normal one, which is not touched.

### Step 5. Useful commands

| Command | What it does |
|---|---|
| `Ctrl + C` | Stop |
| `docker compose up --build` | Start again after changing code |
| `docker compose logs api` | Show the backend's messages |
| `docker compose down` | Stop and remove the containers. Data stays. |
| `docker compose down --volumes` | Same, and **delete the Docker database** |

### Step 6. Open a pull request

```bash
git add Dockerfile .dockerignore docker-compose.yml docs/docker.md
git commit -m "Run the backend and database in Docker"
git push -u origin feat/docker
```

Get one review, then merge.

## If something goes wrong

| What you see | What to do |
|---|---|
| `Cannot connect to the Docker daemon` | Open Docker Desktop and wait until it is running |
| `port is already allocated` | Something else uses port 8000. Stop `python run.py`. |
| `migrate` fails | Run `docker compose logs migrate` and give the output to Claude |
| Your code change does not show up | Start again with `docker compose up --build` |

Remove passwords and email addresses from logs before pasting them into Claude.

## Done when

- [ ] `docker compose up --build` starts without errors
- [ ] http://localhost:8000/health shows `{"status":"ok"}`
- [ ] Sign up, posting with a photo, and chat all work
- [ ] The pull request is merged

Then tell Yujin. The next step is running the same image on the AWS server.
