# VentureDive DE Crash Course — Week 3

An incremental API → Postgres loader in Python. It reads every page of the
[DummyJSON](https://dummyjson.com) `/products` API into a raw table, keeps a
high-water mark so later runs load only new or changed records, retries transient
HTTP errors, and stops with a clear error if the API's response shape changes.

## Folder layout

| Path | What |
|---|---|
| `loader/http_client.py` | GET with exponential backoff for 429/5xx; fail fast on other 4xx (Task 3) |
| `loader/extract.py` | Pagination loop over `limit`/`skip` until `total` is reached (Task 1) |
| `loader/validate.py` | Required-field check on every record (Task 4) |
| `loader/db.py` | `raw_products` and `load_state` tables, inserts, high-water mark (Tasks 1–2) |
| `loader/main.py` | Runs a load: read state → fetch → check count → write + save state in one transaction |
| `tests/` | pytest suite; all HTTP is mocked, and real network access is blocked |
| `docs/ANSWERS.md` | Run output proving each task, plus reflection |

## Run it (clean checkout)

All commands run from this `week-03/` folder. Stop any other week's stack first, since it
also uses port 5432.

```bash
cd week-03
cp .env.example .env          # PowerShell: Copy-Item .env.example .env

# Tests: no internet or database needed
docker compose run --rm --build loader pytest -v

# Load: run it twice; the second run should insert 0 rows
docker compose run --rm loader
docker compose run --rm loader

# Look at the result
docker compose exec pgdatabase psql -U root -d ny_taxi -c "SELECT COUNT(*) FROM raw_products;" -c "SELECT * FROM load_state;"
```

Start over with an empty database: `docker compose down -v`.

## How it works

**Pagination.** Requests `?limit=50&skip=N`, adding the page size to `skip` each time.
It stops when `skip` reaches the `total` the API reported, or when a page comes back
empty. There is also a hard cap on the number of pages. After the loop, the number of
records fetched must equal `total`, or the run fails. `limit=0` is never sent, because
DummyJSON treats it as "return everything in one response".

**High-water mark.** `load_state` stores the latest `meta.updatedAt` loaded so far. DummyJSON
can't filter by date, so each run still reads every page and keeps only records newer
than the mark. Records are upserted by `id`, so a changed product replaces its old row
instead of duplicating it. The rows and the new mark are committed in **one transaction**:
a run that fails partway leaves both untouched and can simply be run again.

**Retries.**

| Response | Behaviour |
|---|---|
| 2xx | return JSON |
| 429, 5xx, connection error/timeout | wait `1s, 2s, 4s, 8s…` (capped at 30s; `Retry-After` honoured), up to 5 retries |
| any other 4xx (400, 401, 403, 404, 422…) | raise immediately, no retry |

**Schema check.** Every record must have `id`, `title`, `price` and `meta.updatedAt`, each
non-null. If any is missing, the run stops with an error that names the missing field
and lists the fields that did arrive, and nothing from that run is written.

> The assignment's example renames `campaign_id` to `campaignId`. DummyJSON products don't
> have `campaign_id`, so the tests apply the same scenario to the product key (`id` →
> `productId`). There is also one test with the literal `campaign_id` → `campaignId` record.

## Why a silent NULL is worse than a failed run

A failed run is loud and cheap. Someone gets alerted, the table still holds the last good
data, and once the loader is fixed it can just be run again. A silent NULL looks like a
successful run, so nobody notices. The bad rows flow into every dashboard and join
downstream: counts and revenue quietly drop, joins on the missing key drop rows, and people
make decisions on wrong numbers. When someone finally spots it, days or weeks later,
you have to work out which rows are affected, reload them, and redo everything built on
top of them. Since the high-water mark has already moved past those records, a normal
re-run won't even fetch them again. It is far cheaper to stop at the moment the API
changes than to clean up after it.
