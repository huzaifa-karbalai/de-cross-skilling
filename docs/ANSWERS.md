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
 Network decrossskilling_default Removed
$ docker volume ls --format '{{.Name}}' | grep ny_taxi
decrossskilling_ny_taxi_postgres_data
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
