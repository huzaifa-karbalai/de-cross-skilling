# Week 1 — Answers

Dataset: NYC yellow taxi trips, January 2021 (`yellow_tripdata_2021-01.csv.gz`, DE Zoomcamp
release), 1,369,765 rows, plus `taxi_zone_lookup.csv` (265 zones).
Queries: [`sql/task2_queries.sql`](../sql/task2_queries.sql).

## Task 1 — Docker Compose + persistence

`docker-compose.yml` runs `postgres:17` and `dpage/pgadmin4`. Postgres data lives on the named
volume `ny_taxi_postgres_data` (pgAdmin settings on `pgadmin_data`).

Proof (run on 2026-12-15):

```text
$ docker compose exec -T pgdatabase psql -U root -d ny_taxi -tAc "SELECT COUNT(*) FROM yellow_taxi_trips;"
1369765
$ docker compose down
 Container pgdatabase Removed
 Network de-week-01_default Removed
$ docker volume ls --format '{{.Name}}' | grep ny_taxi
de-week-01_ny_taxi_postgres_data
$ docker compose up -d --wait
 Container pgdatabase Healthy
$ docker compose exec -T pgdatabase psql -U root -d ny_taxi -tAc "SELECT COUNT(*) FROM yellow_taxi_trips;"
1369765
```

`down` removes the containers and network but not named volumes, so the new container
mounts the same data directory.

## Task 2 — Queries

### (a) Trips per day, January 2021

Filtered to `2021-01-01 <= pickup < 2021-02-01`, because the file contains a few stray records
from 2008/2009 and early February.

| day   | trips  | day   | trips  | day   | trips  |
| ----- | ------ | ----- | ------ | ----- | ------ |
| 01-01 | 24,827 | 01-12 | 50,133 | 01-23 | 42,054 |
| 01-02 | 34,309 | 01-13 | 51,306 | 01-24 | 31,033 |
| 01-03 | 26,345 | 01-14 | 53,051 | 01-25 | 47,423 |
| 01-04 | 44,545 | 01-15 | 53,024 | 01-26 | 47,818 |
| 01-05 | 46,876 | 01-16 | 38,723 | 01-27 | 52,655 |
| 01-06 | 49,547 | 01-17 | 31,985 | 01-28 | 56,444 |
| 01-07 | 50,290 | 01-18 | 37,092 | 01-29 | 54,602 |
| 01-08 | 50,477 | 01-19 | 51,149 | 01-30 | 39,233 |
| 01-09 | 39,911 | 01-20 | 49,437 | 01-31 | 31,183 |
| 01-10 | 29,855 | 01-21 | 53,280 |       |        |
| 01-11 | 46,849 | 01-22 | 54,285 |       |        |

### (b) Top 5 pickup zones by total fare (`SUM(fare_amount)`)

| Borough   | Zone                  | Total fare ($) |
| --------- | --------------------- | -------------- |
| Queens    | JFK Airport           | 1,384,348.15   |
| Manhattan | Upper East Side North | 667,068.77     |
| Manhattan | Upper East Side South | 624,391.14     |
| Queens    | LaGuardia Airport     | 480,249.81     |
| Manhattan | Lenox Hill East       | 474,855.89     |

### (c) Trips with NULL `passenger_count`

**98,352**

### (d) Average tip where tip is not NULL

**$1.92**

## Task 3 — `COUNT(*)` vs `COUNT(passenger_count)`

Here, `COUNT(*)` = 1,369,765 and `COUNT(passenger_count)` = 1,271,413. The difference is
98,352, which is the answer to 2(c).

`COUNT(*)` counts every row in the table no matter what is in it, while `COUNT(passenger_count)`
only counts rows where that column actually has a value and quietly skips the NULLs.
So the gap between the two (98,352) is exactly the number of trips where the passenger count was never recorded, which is why it matches the answer to 2(c).

## Reflection

**What I learned.** Docker Compose makes a database setup reproducible: one file and one
`.env` and anyone can bring up the same Postgres + pgAdmin stack. The key thing for Task 1 was
understanding that containers are disposable but named volumes are not. `docker compose down`
throws away the containers, while `down -v` throws away the data too. On the SQL side, NULLs
were the main lesson: aggregate functions like `COUNT(column)` and `AVG` silently skip them, so
two counts that look like they should match can differ by almost 100k rows.

**What went wrong / was harder than expected.**
- My first load ended up with ~2.24M rows instead of 1,369,765 because two ingestion runs
  overlapped and both appended. I only caught it by comparing the table count with what the
  loader reported. Now I always check row counts against the source after a load.
- The "January 2021" file isn't purely January: it has stray trips from 2008/2009 and
  February 2021, so the per-day query needs an explicit date filter.
- When I moved the project into a `week-01/` folder, the volume name changed with it, because
  Compose names volumes after the project folder. Pinning `name:` in the compose file fixed it.

**What I'd do differently.** Make the loader safe to re-run (truncate or load into a staging
table, then swap), add a quick data-quality check step (row counts, date range, NULL counts)
right after ingestion, and add indexes on the pickup datetime and location columns before
running analytical queries.
