"""Postgres tables and writes for the raw load and its high-water mark (Tasks 1 and 2)."""
import json
import os
from datetime import datetime

import psycopg2
from psycopg2.extras import execute_values

DDL = """
CREATE TABLE IF NOT EXISTS raw_products (
    id          INTEGER PRIMARY KEY,
    updated_at  TIMESTAMPTZ NOT NULL,      -- copied from payload->meta->updatedAt
    payload     JSONB       NOT NULL,      -- the record exactly as the API sent it
    loaded_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS load_state (
    source           TEXT PRIMARY KEY,
    high_water_mark  TIMESTAMPTZ NOT NULL,
    last_run_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_run_rows    INTEGER     NOT NULL
);
"""


def connect():
    return psycopg2.connect(
        host=os.getenv("PG_HOST", "localhost"),
        port=os.getenv("PG_PORT", "5432"),
        user=os.environ["PG_USER"],
        password=os.environ["PG_PASSWORD"],
        dbname=os.environ["PG_DB"],
    )


def ensure_tables(cur) -> None:
    cur.execute(DDL)


def get_high_water_mark(cur, source: str) -> datetime | None:
    cur.execute("SELECT high_water_mark FROM load_state WHERE source = %s", (source,))
    row = cur.fetchone()
    return row[0] if row else None


def insert_records(cur, records: list[dict]) -> int:
    """Insert new records, or update ones already loaded. Returns rows written."""
    if not records:
        return 0
    rows = [(r["id"], r["meta"]["updatedAt"], json.dumps(r)) for r in records]
    execute_values(
        cur,
        """
        INSERT INTO raw_products (id, updated_at, payload) VALUES %s
        ON CONFLICT (id) DO UPDATE
            SET updated_at = EXCLUDED.updated_at,
                payload    = EXCLUDED.payload,
                loaded_at  = now()
        """,
        rows,
    )
    return len(rows)


def save_high_water_mark(cur, source: str, hwm: datetime | str, rows: int) -> None:
    cur.execute(
        """
        INSERT INTO load_state (source, high_water_mark, last_run_rows) VALUES (%s, %s, %s)
        ON CONFLICT (source) DO UPDATE
            SET high_water_mark = EXCLUDED.high_water_mark,
                last_run_at     = now(),
                last_run_rows   = EXCLUDED.last_run_rows
        """,
        (source, hwm, rows),
    )


def count_rows(cur) -> int:
    cur.execute("SELECT COUNT(*) FROM raw_products")
    return cur.fetchone()[0]
