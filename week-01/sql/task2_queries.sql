-- Task 2: NYC yellow taxi, January 2021
-- Tables: yellow_taxi_trips (trips), zones (taxi_zone_lookup)
-- Run: docker compose exec -T pgdatabase psql -U root -d ny_taxi < sql/task2_queries.sql

-- (a) Trips per day for January
--     The source file contains a few stray records dated outside Jan 2021,
--     so filter on the pickup timestamp explicitly.
SELECT
    CAST(tpep_pickup_datetime AS DATE) AS trip_day,
    COUNT(*)                           AS trips
FROM yellow_taxi_trips
WHERE tpep_pickup_datetime >= '2021-01-01'
  AND tpep_pickup_datetime <  '2021-02-01'
GROUP BY trip_day
ORDER BY trip_day;

-- (b) Top 5 pickup zones by total fare
SELECT
    z."Borough",
    z."Zone"                        AS pickup_zone,
    ROUND(SUM(t.fare_amount)::numeric, 2) AS total_fare
FROM yellow_taxi_trips t
JOIN zones z
  ON t."PULocationID" = z."LocationID"
GROUP BY z."Borough", z."Zone"
ORDER BY total_fare DESC
LIMIT 5;

-- (c) Number of trips with a NULL passenger_count
SELECT COUNT(*) AS trips_with_null_passenger_count
FROM yellow_taxi_trips
WHERE passenger_count IS NULL;

-- (d) Average tip for trips where tip is not NULL
SELECT ROUND(AVG(tip_amount)::numeric, 2) AS avg_tip
FROM yellow_taxi_trips
WHERE tip_amount IS NOT NULL;

-- Supporting query for Task 3: COUNT(*) vs COUNT(passenger_count)
SELECT
    COUNT(*)               AS all_rows,
    COUNT(passenger_count) AS rows_with_passenger_count,
    COUNT(*) - COUNT(passenger_count) AS difference
FROM yellow_taxi_trips;
