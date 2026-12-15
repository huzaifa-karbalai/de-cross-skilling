-- Task 2: raw_orders receives the same order_id several times with different
-- updated_at. Keep only the latest version of each order.
--
-- Number the versions of each order newest-first and keep row 1.
-- order_id/updated_at ties are broken by status so the result is deterministic.
SELECT order_id, customer_id, order_date, status, amount, updated_at
FROM (
    SELECT
        r.*,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY updated_at DESC, status
        ) AS rn
    FROM raw_orders r
) versions
WHERE rn = 1
ORDER BY order_id;

-- Postgres-only shorthand that gives the same result:
-- SELECT DISTINCT ON (order_id) *
-- FROM raw_orders
-- ORDER BY order_id, updated_at DESC, status;
