# PipelineIQ Backend

Production-ready FastAPI backend scaffold for a lead processing system.

## Stack

- Python 3.11+
- FastAPI
- PostgreSQL with SQLAlchemy 2.0 async style
- Alembic migrations
- Redis async client
- Structured JSON logging
- Docker + Docker Compose

## Project Structure

```text
app/
  main.py
  core/
    config.py
    logging.py
  domain/
    enums.py
    models.py
  services/
    health.py
  infrastructure/
    db.py
    redis.py
  api/routes/
    health.py
alembic/
  env.py
  versions/
docker-compose.yml
Dockerfile
pyproject.toml
```

## Run With Docker

```bash
docker compose up --build
```

The API will be available at:

```text
http://localhost:8000
```

Health check:

```bash
curl http://localhost:8000/health
```

## Run Locally

Start dependencies:

```bash
cp .env.example .env
docker compose up -d postgres redis
```

Install the app:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

For local execution, set `POSTGRES_HOST=localhost` and `REDIS_HOST=localhost` in `.env`.

Run migrations:

```bash
alembic upgrade head
```

Start the API:

```bash
uvicorn app.main:app --reload
```

## Create New Migrations

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

Routes should stay thin and delegate behavior to services. Infrastructure modules own database and Redis connections, while domain modules define core data structures and enums.

Development Docker runs with `--reload` by default. For production-style container startup, set `UVICORN_RELOAD=false` or use the image default command from the Dockerfile, which starts Uvicorn without reload.
