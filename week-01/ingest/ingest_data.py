"""Load NYC yellow taxi trips (Jan 2021) and the taxi zone lookup into Postgres.

Mirrors the DE Zoomcamp Module 1 ingestion: download CSV, read in chunks,
fix datetime dtypes, append to Postgres via SQLAlchemy.
"""
import argparse
import os
from time import time

import pandas as pd
from sqlalchemy import create_engine

BASE = "https://github.com/DataTalksClub/nyc-tlc-data/releases/download"
DEFAULT_TRIPS_URL = f"{BASE}/yellow/yellow_tripdata_2021-01.csv.gz"
DEFAULT_ZONES_URL = f"{BASE}/misc/taxi_zone_lookup.csv"

DTYPES = {
    "VendorID": "Int64",
    "passenger_count": "Int64",
    "trip_distance": "float64",
    "RatecodeID": "Int64",
    "store_and_fwd_flag": "string",
    "PULocationID": "Int64",
    "DOLocationID": "Int64",
    "payment_type": "Int64",
    "fare_amount": "float64",
    "extra": "float64",
    "mta_tax": "float64",
    "tip_amount": "float64",
    "tolls_amount": "float64",
    "improvement_surcharge": "float64",
    "total_amount": "float64",
    "congestion_surcharge": "float64",
}
PARSE_DATES = ["tpep_pickup_datetime", "tpep_dropoff_datetime"]


def env(name, default=None):
    value = os.getenv(name, default)
    if value is None:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trips-url", default=DEFAULT_TRIPS_URL)
    parser.add_argument("--zones-url", default=DEFAULT_ZONES_URL)
    parser.add_argument("--trips-table", default="yellow_taxi_trips")
    parser.add_argument("--zones-table", default="zones")
    parser.add_argument("--chunksize", type=int, default=100_000)
    args = parser.parse_args()

    engine = create_engine(
        f"postgresql://{env('PG_USER')}:{env('PG_PASSWORD')}"
        f"@{env('PG_HOST', 'localhost')}:{env('PG_PORT', '5432')}/{env('PG_DB')}"
    )

    # Zones (small, single shot)
    zones = pd.read_csv(args.zones_url)
    zones.to_sql(args.zones_table, engine, if_exists="replace", index=False)
    print(f"Loaded {len(zones)} rows into {args.zones_table}")

    # Trips (large, chunked)
    reader = pd.read_csv(
        args.trips_url,
        dtype=DTYPES,
        parse_dates=PARSE_DATES,
        iterator=True,
        chunksize=args.chunksize,
    )
    total = 0
    for i, chunk in enumerate(reader):
        start = time()
        # First chunk recreates the table so re-runs don't duplicate data.
        mode = "replace" if i == 0 else "append"
        chunk.to_sql(args.trips_table, engine, if_exists=mode, index=False)
        total += len(chunk)
        print(f"chunk {i}: {len(chunk)} rows in {time() - start:.1f}s (total {total})")

    print(f"Done. {total} rows in {args.trips_table}")


if __name__ == "__main__":
    main()
