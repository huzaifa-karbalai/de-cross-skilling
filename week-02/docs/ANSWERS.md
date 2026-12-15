# Week 2 — Answers

Data: NYC yellow taxi trips, January 2021 (1,369,765 rows, loaded with the Week 1 loader), plus
a small hand-made orders dataset in [`init/01_orders.sql`](../init/01_orders.sql):
`raw_orders` (19 rows: 10 orders, several versions each) and `orders` (10 clean rows, 4 customers).

## Task 1 — First and latest order per customer (window functions)

Query: [`sql/task1_first_latest_order.sql`](../sql/task1_first_latest_order.sql)

```text
 customer_id | first_order_date | latest_order_date | first_order_id | latest_order_id 
-------------+------------------+-------------------+----------------+-----------------
           2 | 2026-01-05       | 2026-02-28        |            102 |             107
           1 | 2026-01-03       | 2026-03-22        |            101 |             109
           4 | 2026-01-15       | 2026-04-02        |            104 |             110
           3 | 2026-01-07       | 2026-01-07        |            103 |             103
(4 rows)
```

## Task 2 — Keep only the latest version of each order

Query: [`sql/task2_latest_version.sql`](../sql/task2_latest_version.sql)

`ROW_NUMBER()` partitioned by `order_id`, ordered by `updated_at DESC`, keep `rn = 1`.
19 raw rows → 10 orders:

| order_id | customer_id | status    | amount | updated_at       |
| -------- | ----------- | --------- | ------ | ---------------- |
| 101      | 1           | delivered | 40.00  | 2026-01-06 15:30 |
| 102      | 2           | delivered | 18.00  | 2026-01-08 09:10 |
| 103      | 3           | shipped   | 99.99  | 2026-01-09 07:30 |
| 104      | 4           | placed    | 12.00  | 2026-01-15 08:00 |
| 105      | 1           | placed    | 25.50  | 2026-02-10 10:00 |
| 106      | 4           | delivered | 33.00  | 2026-02-17 13:00 |
| 107      | 2           | placed    | 60.00  | 2026-02-28 14:00 |
| 108      | 4           | placed    | 47.25  | 2026-03-01 09:30 |
| 109      | 1           | cancelled | 80.00  | 2026-03-23 08:00 |
| 110      | 4           | delivered | 21.00  | 2026-04-05 17:00 |

Check: order 102's amount correction (15.00 → 18.00) and order 109's cancellation both come
through, so the newest version wins.

## Task 3 — `EXPLAIN ANALYZE` before and after an index

Script: [`sql/task3_explain_index.sql`](../sql/task3_explain_index.sql).
Filter: `WHERE "PULocationID" = 132` (JFK Airport, 32,371 of 1,369,765 trips ≈ 2.4%).

**Before (no index):**

```text
 Gather  (cost=1000.00..39954.99 rows=30728 width=138) (actual time=0.231..63.681 rows=32371 loops=1)
   Workers Planned: 2
   Workers Launched: 2
   ->  Parallel Seq Scan on yellow_taxi_trips  (cost=0.00..35882.19 rows=12803 width=138) (actual time=0.035..55.396 rows=10790 loops=3)
         Filter: ("PULocationID" = 132)
         Rows Removed by Filter: 445798
 Planning Time: 0.166 ms
 Execution Time: 65.312 ms
```

**After (`CREATE INDEX idx_trips_pulocationid ON yellow_taxi_trips ("PULocationID")`):**

```text
 Bitmap Heap Scan on yellow_taxi_trips  (cost=364.37..30887.43 rows=32509 width=138) (actual time=4.496..36.534 rows=32371 loops=1)
   Recheck Cond: ("PULocationID" = 132)
   Heap Blocks: exact=15011
   ->  Bitmap Index Scan on idx_trips_pulocationid  (cost=0.00..356.25 rows=32509 width=0) (actual time=2.409..2.409 rows=32371 loops=1)
         Index Cond: ("PULocationID" = 132)
 Planning Time: 0.314 ms
 Execution Time: 37.614 ms
```

**Node that changed:** `Parallel Seq Scan` (under `Gather`) → `Bitmap Heap Scan` driven by a
`Bitmap Index Scan` on `idx_trips_pulocationid`. Execution time went from 65 ms to 38 ms.

Without an index, Postgres has no way to know where the JFK trips are, so it has to read every
row in the table and throw away the ~98% that don't match (`Rows Removed by Filter`). It splits
that work across 2 parallel workers to speed it up. With the index, it can look up just the
matching rows first and then fetch only those pages.

It picked a *bitmap* scan rather than a plain Index Scan because 32k rows is too many to fetch
one at a time: they are scattered over ~15k pages, and a plain index scan would jump back and
forth around the table, possibly reading the same page many times. The bitmap scan first collects
all matching row locations from the index, sorts them by page, and then reads each page once in
order. For a very rare value (Newark, 53 rows) the same index makes the query take 0.3 ms.

Observations from the runs, for reference:
- On the very first run after creating the index, the indexed query was *slower* (97 ms vs 68 ms)
  because the table pages weren't in memory yet. Repeat runs were consistently faster.
- `Heap Blocks: exact=15011`: the 32k JFK trips are spread across ~15k of the table's pages.
- For a rare value (`"PULocationID" = 1`, Newark, 53 trips) the indexed query takes 0.3 ms.

## Task 4 — Running 7-day total of trips per day

Query: [`sql/task4_running_7day_total.sql`](../sql/task4_running_7day_total.sql)

`SUM(trips) OVER (ORDER BY trip_day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)`
over daily counts. `RANGE` with an interval counts calendar days, so a day with no trips can't
stretch the window past 7 days, as `ROWS 6 PRECEDING` would. The first 6 days are partial windows.

| day   | trips  | 7-day total | day   | trips  | 7-day total |
| ----- | ------ | ----------- | ----- | ------ | ----------- |
| 01-01 | 24,827 | 24,827      | 01-17 | 31,985 | 325,071     |
| 01-02 | 34,309 | 59,136      | 01-18 | 37,092 | 315,314     |
| 01-03 | 26,345 | 85,481      | 01-19 | 51,149 | 316,330     |
| 01-04 | 44,545 | 130,026     | 01-20 | 49,437 | 314,461     |
| 01-05 | 46,876 | 176,902     | 01-21 | 53,280 | 314,690     |
| 01-06 | 49,547 | 226,449     | 01-22 | 54,285 | 315,951     |
| 01-07 | 50,290 | 276,739     | 01-23 | 42,054 | 319,282     |
| 01-08 | 50,477 | 302,389     | 01-24 | 31,033 | 318,330     |
| 01-09 | 39,911 | 307,991     | 01-25 | 47,423 | 328,661     |
| 01-10 | 29,855 | 311,501     | 01-26 | 47,818 | 325,330     |
| 01-11 | 46,849 | 313,805     | 01-27 | 52,655 | 328,548     |
| 01-12 | 50,133 | 317,062     | 01-28 | 56,444 | 331,712     |
| 01-13 | 51,306 | 318,821     | 01-29 | 54,602 | 332,029     |
| 01-14 | 53,051 | 321,582     | 01-30 | 39,233 | 329,208     |
| 01-15 | 53,024 | 324,129     | 01-31 | 31,183 | 329,358     |
| 01-16 | 38,723 | 322,941     |       |        |             |

## Reflection

**What I learned.** Window functions let you compare a row with other rows of the same group
without collapsing them like `GROUP BY` does. `ROW_NUMBER()` with `PARTITION BY` is the standard
dedup pattern for feeds where the same record arrives many times, and a `RANGE` frame with an
interval is the safer way to build rolling totals over dates. On the performance side,
`EXPLAIN ANALYZE` showed me what the database actually does rather than what I assume it does.

**What surprised me.**
- The first indexed run was *slower* than the full scan, because nothing was cached yet. One
  timing is not a benchmark; I ran each plan several times before trusting the numbers.
- Postgres didn't use a plain Index Scan but a Bitmap Heap Scan, because the matching rows are
  spread across ~15k pages. Whether an index helps depends on how many rows match, not just on
  whether the index exists.
- The task said `pulocationid`, but the loaded column is `"PULocationID"` with quotes, because
  pandas kept the CSV's mixed-case names. Lowercasing column names at load time would avoid that.

**What I'd do differently.** Lowercase column names in the loader, create indexes as part of
the load step for columns that are filtered often, and for deduplication add a tiebreaker column
so two versions with the same `updated_at` can't give a random result.
