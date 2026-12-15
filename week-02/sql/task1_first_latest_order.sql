-- Task 1: For every customer, return the first and latest order date and order ID
-- in one query using window functions. Table: orders

SELECT DISTINCT
       customer_id,
       MIN(order_date) OVER (PARTITION BY customer_id) AS first_order_date,
       MAX(order_date) OVER (PARTITION BY customer_id) AS latest_order_date,
       FIRST_VALUE(order_id) OVER (
           PARTITION BY customer_id
           ORDER BY order_date ASC, order_id ASC
       ) AS first_order_id,
       FIRST_VALUE(order_id) OVER (
           PARTITION BY customer_id
           ORDER BY order_date DESC, order_id DESC
       ) AS latest_order_id
FROM orders;