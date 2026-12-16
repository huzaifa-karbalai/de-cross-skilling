"""Incremental load of DummyJSON products into Postgres.

    python -m loader.main [--page-size 50]

1. Read the high-water mark (latest updatedAt loaded so far) from load_state.
2. Page through the whole API. DummyJSON can't filter by updatedAt, so filtering
   happens here: keep only records newer than the high-water mark.
3. Check that the number of records fetched equals the `total` the API reported.
4. Write the new records and move the high-water mark forward, in ONE transaction:
   either both happen or neither does, so a failed run can be re-run safely.
"""
import argparse
import logging
from datetime import datetime

from . import db
from .extract import iter_pages

SOURCE = "dummyjson.products"

log = logging.getLogger("loader")


class CountMismatchError(Exception):
    pass


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value)  # handles the trailing "Z" (Python 3.11+)


def run(conn, *, page_size: int = 50, pages=None) -> dict:
    pages = pages if pages is not None else iter_pages("products", page_size=page_size)

    with conn:  # commits on success, rolls back on any exception
        with conn.cursor() as cur:
            db.ensure_tables(cur)
            hwm = db.get_high_water_mark(cur, SOURCE)
            log.info("high-water mark before run: %s", hwm or "none (first run)")

            fetched, new_records, total, n_pages = 0, [], None, 0
            for n_pages, records, total in pages:
                fetched += len(records)
                for r in records:
                    if hwm is None or parse_ts(r["meta"]["updatedAt"]) > hwm:
                        new_records.append(r)

            if total is None:
                raise CountMismatchError("API returned no pages at all")
            if fetched != total:
                raise CountMismatchError(f"Fetched {fetched} records but the API reported total={total}")

            written = db.insert_records(cur, new_records)
            new_hwm = max([parse_ts(r["meta"]["updatedAt"]) for r in new_records], default=hwm)
            if new_hwm is not None:
                db.save_high_water_mark(cur, SOURCE, new_hwm, written)
            table_rows = db.count_rows(cur)

    summary = {
        "pages": n_pages,
        "fetched": fetched,
        "api_total": total,
        "rows_inserted": written,
        "table_rows": table_rows,
        "hwm_before": hwm.isoformat() if hwm else None,
        "hwm_after": new_hwm.isoformat() if new_hwm else None,
    }
    log.info("summary: %s", summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--page-size", type=int, default=50)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    conn = db.connect()
    try:
        s = run(conn, page_size=args.page_size)
    finally:
        conn.close()

    print()
    print(f"Pages fetched      : {s['pages']}")
    print(f"Records fetched    : {s['fetched']}  (API total: {s['api_total']})  -> {'MATCH' if s['fetched'] == s['api_total'] else 'MISMATCH'}")
    print(f"Rows inserted      : {s['rows_inserted']}")
    print(f"Rows in raw table  : {s['table_rows']}")
    print(f"High-water mark    : {s['hwm_before']} -> {s['hwm_after']}")


if __name__ == "__main__":
    main()
