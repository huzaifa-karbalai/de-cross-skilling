# Week 3 — Answers

Source: DummyJSON `/products` (`https://dummyjson.com/products?limit=50&skip=N`), which reports
`total: 194`. Target: Postgres table `raw_products`, with state in `load_state`.
Code and design notes: [`../README.md`](../README.md).

## Task 1 — Load every page; the loop stops; counts match

First run (`docker compose run --rm loader`, page size 50):

```text
INFO loader: high-water mark before run: none (first run)
INFO loader.extract: page 1: skip=0 got 50 records (total reported: 194)
INFO loader.extract: page 2: skip=50 got 50 records (total reported: 194)
INFO loader.extract: page 3: skip=100 got 50 records (total reported: 194)
INFO loader.extract: page 4: skip=150 got 44 records (total reported: 194)
INFO loader.extract: reached total (194), stopping after page 4

Pages fetched      : 4
Records fetched    : 194  (API total: 194)  -> MATCH
Rows inserted      : 194
Rows in raw table  : 194
High-water mark    : None -> 2026-08-31T22:07:29.958000+00:00
```

- **The loop stops on the last page:** page 4 is a partial page (44 records), and
  `skip` then reaches 194 = `total`, so no fifth request is made.
- **Counts match:** 194 fetched = 194 reported = 194 rows in the table (194 distinct ids).
- If they ever differ, the run fails with `CountMismatchError` and nothing is committed
  (`test_run_fails_when_fetched_count_differs_from_total`).
- Mocked tests also cover: stopping on the last page without requesting past the end,
  stopping on an empty page even when `total` is wrong, and the page cap for an API
  that never stops.

## Task 2 — High-water mark; second run inserts zero rows

Second run, immediately after the first:

```text
INFO loader: high-water mark before run: 2026-08-31 22:07:29.958000+00:00
INFO loader.extract: page 1: skip=0 got 50 records (total reported: 194)
...
INFO loader.extract: reached total (194), stopping after page 4

Pages fetched      : 4
Records fetched    : 194  (API total: 194)  -> MATCH
Rows inserted      : 0
Rows in raw table  : 194
High-water mark    : 2026-08-31T22:07:29.958000+00:00 -> 2026-08-31T22:07:29.958000+00:00
```

State table after both runs:

```text
       source       |      high_water_mark       |          last_run_at          | last_run_rows
--------------------+----------------------------+-------------------------------+---------------
 dummyjson.products | 2026-08-31 22:07:29.958+00 | 2026-12-16 11:02:37.306478+00 |             0
```

`test_only_records_newer_than_hwm_are_loaded` shows the other half: when one product's
`updatedAt` moves forward, the next run loads exactly that one record.

## Task 3 — Retries and fail-fast, proven with mocked responses

`docker compose run --rm --build loader pytest -v`: **22 passed in 0.11s**. All HTTP is
mocked with `responses`, and `conftest.py` blocks real network sockets, so no test can
reach the live API.

| Test | Proves |
|---|---|
| `test_429_is_retried_then_succeeds` | 429 → retried after 1s → success (2 calls) |
| `test_5xx_backoff_doubles_each_attempt` | 500, 502, 503 → waits 1s, 2s, 4s → success |
| `test_backoff_is_capped` | delays stop growing at `max_delay` |
| `test_429_retry_after_header_is_respected` | `Retry-After: 7` → waits 7s |
| `test_gives_up_after_max_retries` | permanent 503 → `RetriesExhaustedError` after 4 attempts |
| `test_network_error_is_retried` | connection reset → retried |
| `test_other_4xx_fails_immediately[400/401/403/404/422]` | exactly 1 call, 0 waits, `NonRetryableHTTPError` |

## Task 4 — Renamed required field fails loudly

Mocked page where product 3 arrives as `productId` instead of `id`
(`test_renamed_key_in_api_response_fails_loudly`):

```text
SchemaError: Record is missing required field(s) ['id']. The API response shape may
have changed. Fields received: [meta, price, productId, title]. Nothing from this run
was written.
```

- `test_renamed_field_writes_nothing`: valid records fetched earlier in the same run are
  **not** written, and the high-water mark doesn't move.
- `test_null_required_value_also_fails`: a field that is present but `null` also fails.
- `test_renamed_nested_field_fails`: `meta.updatedAt` → `meta.updated_at` fails.
- `test_assignment_example_campaign_id_renamed`: the brief's own example
  (`campaign_id` → `campaignId`) through the same validator.

Why a silent NULL is worse than a failed run: see the
[README](../README.md#why-a-silent-null-is-worse-than-a-failed-run).

## Reflection

**What I learned.** A loader that "works" on the happy path is the easy part. Most of the
code here is about the unhappy paths: knowing when to stop paginating, what to do when
the API is rate-limiting or down, and what to do when its shape changes. Mocking HTTP with
`responses` and making `sleep` injectable meant I could test a 30-second backoff sequence
in milliseconds, without touching the real API.

**What surprised me.**
- DummyJSON returned `403 Forbidden` to Python's default `urllib` user agent, so the
  client sends its own `User-Agent`. That one isn't retryable, which is exactly the
  fail-fast case.
- `limit=0` on DummyJSON returns the whole collection in one response. A loop built
  on that would "pass" without ever testing pagination.
- The API can't filter by `updatedAt`, so the high-water mark saves writes but not
  requests: every run still reads all pages.

**What I'd do differently.** Write the state update in the same transaction from the start
(I did, but it's easy to miss). Use `>=` with upsert-by-id if two records can share the same
timestamp, since strict `>` could skip one that arrives late with the boundary timestamp.
For a large API, I'd ask for server-side `updated_since` filtering instead of scanning
every page.
