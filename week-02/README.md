# VentureDive DE Crash Course — Week 2

Window functions, deduplication, indexes and `EXPLAIN ANALYZE`, on the NYC taxi data from
Week 1 plus a small orders dataset.

## Folder layout

| Path | What |
|---|---|
| `docker-compose.yml` | Postgres 17 + pgAdmin; reuses the Week 1 loader (`../week-01/ingest`) |
| `init/01_orders.sql` | Creates and fills `raw_orders` and `orders` on first start |
| `sql/task1_first_latest_order.sql` | Task 1: first and latest order per customer |
| `sql/task2_latest_version.sql` | Task 2: latest version of each order |
| `sql/task3_explain_index.sql` | Task 3: `EXPLAIN ANALYZE` before and after an index |
| `sql/task4_running_7day_total.sql` | Task 4: running 7-day trip total |
| `docs/ANSWERS.md` | Results, plans, explanation, reflection |

## Run it (clean checkout)

All commands run from this `week-02/` folder. Stop the Week 1 stack first
(`docker compose down` in `week-01/`) since both use ports 5432 and 8085.

```bash
cd week-02

# 1. Credentials
cp .env.example .env          # PowerShell: Copy-Item .env.example .env

# 2. Start Postgres + pgAdmin (orders tables are created automatically)
docker compose up -d

# 3. Load the taxi data (~1.4M trips, a few minutes)
docker compose run --rm --build ingest

# 4. Run the tasks
docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task1_first_latest_order.sql
docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task2_latest_version.sql
docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task3_explain_index.sql
docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task4_running_7day_total.sql
```

`init/` scripts only run when the data volume is empty. To recreate the orders tables from
scratch: `docker compose down -v`, then start again from step 2.

Note: `EXPLAIN ANALYZE` timings vary between runs. The first run after starting the database is
slower because nothing is cached yet; run Task 3 twice for stable numbers.

## Clean up

```bash
docker compose down -v
```
