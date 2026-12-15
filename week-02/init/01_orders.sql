-- Small, hand-made orders dataset for Week 2 Tasks 1 and 2.
-- Loaded automatically by Postgres on first start (docker-entrypoint-initdb.d).

-- raw_orders: an append-only feed. The same order_id arrives several times as its
-- status/amount change; updated_at tells which version is newest.
CREATE TABLE raw_orders (
    order_id    INT            NOT NULL,
    customer_id INT            NOT NULL,
    order_date  DATE           NOT NULL,
    status      TEXT           NOT NULL,
    amount      NUMERIC(10, 2) NOT NULL,
    updated_at  TIMESTAMP      NOT NULL
);

INSERT INTO raw_orders (order_id, customer_id, order_date, status, amount, updated_at) VALUES
    -- customer 1
    (101, 1, '2026-01-03', 'placed',    40.00, '2026-01-03 09:00'),
    (101, 1, '2026-01-03', 'shipped',   40.00, '2026-01-04 12:00'),
    (101, 1, '2026-01-03', 'delivered', 40.00, '2026-01-06 15:30'),
    (105, 1, '2026-02-10', 'placed',    25.50, '2026-02-10 10:00'),
    (109, 1, '2026-03-22', 'placed',    80.00, '2026-03-22 18:45'),
    (109, 1, '2026-03-22', 'cancelled', 80.00, '2026-03-23 08:00'),
    -- customer 2
    (102, 2, '2026-01-05', 'placed',    15.00, '2026-01-05 11:00'),
    (102, 2, '2026-01-05', 'placed',    18.00, '2026-01-05 11:20'),  -- amount corrected
    (102, 2, '2026-01-05', 'delivered', 18.00, '2026-01-08 09:10'),
    (107, 2, '2026-02-28', 'placed',    60.00, '2026-02-28 14:00'),
    -- customer 3 (single order)
    (103, 3, '2026-01-07', 'placed',    99.99, '2026-01-07 16:00'),
    (103, 3, '2026-01-07', 'shipped',   99.99, '2026-01-09 07:30'),
    -- customer 4
    (104, 4, '2026-01-15', 'placed',    12.00, '2026-01-15 08:00'),
    (106, 4, '2026-02-14', 'placed',    33.00, '2026-02-14 19:00'),
    (106, 4, '2026-02-14', 'delivered', 33.00, '2026-02-17 13:00'),
    (108, 4, '2026-03-01', 'placed',    47.25, '2026-03-01 09:30'),
    (110, 4, '2026-04-02', 'placed',    21.00, '2026-04-02 12:00'),
    (110, 4, '2026-04-02', 'shipped',   21.00, '2026-04-03 10:00'),
    (110, 4, '2026-04-02', 'delivered', 21.00, '2026-04-05 17:00');

-- orders: one row per order (the clean version), used for Task 1.
CREATE TABLE orders (
    order_id    INT PRIMARY KEY,
    customer_id INT            NOT NULL,
    order_date  DATE           NOT NULL,
    status      TEXT           NOT NULL,
    amount      NUMERIC(10, 2) NOT NULL
);

INSERT INTO orders (order_id, customer_id, order_date, status, amount) VALUES
    (101, 1, '2026-01-03', 'delivered', 40.00),
    (105, 1, '2026-02-10', 'placed',    25.50),
    (109, 1, '2026-03-22', 'cancelled', 80.00),
    (102, 2, '2026-01-05', 'delivered', 18.00),
    (107, 2, '2026-02-28', 'placed',    60.00),
    (103, 3, '2026-01-07', 'shipped',   99.99),
    (104, 4, '2026-01-15', 'placed',    12.00),
    (106, 4, '2026-02-14', 'delivered', 33.00),
    (108, 4, '2026-03-01', 'placed',    47.25),
    (110, 4, '2026-04-02', 'delivered', 21.00);
