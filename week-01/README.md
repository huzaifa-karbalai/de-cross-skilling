# VentureDive DE Crash Course — Week 1

Postgres + pgAdmin in Docker Compose, NYC yellow taxi data (January 2021) loaded
from the [DE Zoomcamp Module 1](https://github.com/DataTalksClub/data-engineering-zoomcamp) source, and SQL answers for the Week 1 tasks.

## Folder layout

| Path | What |
|---|---|
| `docker-compose.yml` | Postgres 17 + pgAdmin, data on named volumes; `ingest` loader behind a profile |
| `ingest/` | Dockerized Python loader (pandas + SQLAlchemy, chunked) |
| `sql/task2_queries.sql` | One query per Task 2 question |
| `docs/ANSWERS.md` | Results, Task 3 explanation, persistence proof, reflection |
| `.env.example` | Template for credentials (`.env` is git-ignored) |

## Prerequisites

- Docker Desktop (Compose v2)
- ~1 GB free disk, internet access (the loader downloads the dataset)

## Run it (clean checkout)

All commands run from this `week-01/` folder.

```bash
cd week-01

# 1. Credentials
cp .env.example .env          # PowerShell: Copy-Item .env.example .env

# 2. Start Postgres + pgAdmin
docker compose up -d

# 3. Load the data (one-off container; ~1.4M trips + 265 zones, takes a few minutes)
docker compose run --rm --build ingest

# 4. Run the Task 2 queries
docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task2_queries.sql
```

pgAdmin: http://localhost:8085 (login from `.env`). Register a server with
host `pgdatabase`, port `5432`, user/password from `.env`.

## Task 1 — prove data survives `down` / `up`

```bash
docker compose exec pgdatabase psql -U root -d ny_taxi -c "SELECT COUNT(*) FROM yellow_taxi_trips;"
docker compose down            # containers removed, named volume kept
docker volume ls | grep de-week-01_ny_taxi_postgres_data
docker compose up -d
docker compose exec pgdatabase psql -U root -d ny_taxi -c "SELECT COUNT(*) FROM yellow_taxi_trips;"
```

Same count before and after. (`docker compose down -v` would delete the volume, so don't use `-v` for this test.)

## Clean up

```bash
docker compose down -v   # also removes the data volumes
```
