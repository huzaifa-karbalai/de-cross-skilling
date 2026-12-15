-- Task 4: running 7-day total of trips per day (January 2021).
--
-- RANGE with an interval looks back 6 calendar days from the current day, so the
-- window stays correct even if a day has no trips (ROWS 6 PRECEDING would
-- silently reach further back when days are missing).
WITH daily AS (
    SELECT
        CAST(tpep_pickup_datetime AS DATE) AS trip_day,
        COUNT(*)                           AS trips
    FROM yellow_taxi_trips
    WHERE tpep_pickup_datetime >= '2021-01-01'
      AND tpep_pickup_datetime <  '2021-02-01'
    GROUP BY 1
)
SELECT
    trip_day,
    trips,
    SUM(trips) OVER (
        ORDER BY trip_day
        RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW
    ) AS running_7day_trips
FROM daily
ORDER BY trip_day;
