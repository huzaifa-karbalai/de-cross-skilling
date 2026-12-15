-- Task 3: EXPLAIN ANALYZE a filter on pickup location, before and after an index.
-- Location 132 = JFK Airport (~32k of 1.37M trips, about 2%).
--
-- The loader keeps the CSV's mixed-case column names, so the column is "PULocationID"
-- (quoted). Unquoted pulocationid would not resolve.
--
-- Re-runnable: drops the index first so the "before" plan is always a true baseline.

DROP INDEX IF EXISTS idx_trips_pulocationid;
ANALYZE yellow_taxi_trips;

\echo '===== BEFORE (no index) ====='
EXPLAIN ANALYZE
SELECT *
FROM yellow_taxi_trips
WHERE "PULocationID" = 132;

CREATE INDEX idx_trips_pulocationid ON yellow_taxi_trips ("PULocationID");
ANALYZE yellow_taxi_trips;

\echo '===== AFTER (index on PULocationID) ====='
EXPLAIN ANALYZE
SELECT *
FROM yellow_taxi_trips
WHERE "PULocationID" = 132;
