-- DuckDB 2.0.1 classroom queries.
-- Run from duckdb_demo_project after run_demo.py has generated data/sales.csv,
-- data/sales.parquet and data/retail_demo.duckdb.

-- 1. Version and settings
SELECT version();
SELECT current_setting('threads');

-- 2. A CSV file is queryable as a table source without importing it first.
SELECT region, channel, COUNT(*) AS order_rows,
       ROUND(SUM(quantity * unit_price * (1 - discount)), 2) AS revenue
FROM read_csv_auto('data/sales.csv', header = true)
WHERE status = 'completed'
GROUP BY region, channel
ORDER BY revenue DESC;

-- 3. Parquet is also queryable directly.
SELECT region, COUNT(*) AS orders,
       ROUND(SUM(quantity * unit_price), 2) AS gross_revenue
FROM read_parquet('data/sales.parquet')
WHERE order_ts >= TIMESTAMP '2025-10-01 00:00:00'
  AND order_ts < TIMESTAMP '2025-12-01 00:00:00'
GROUP BY region
ORDER BY region;

-- 4. Inspect how DuckDB executes the query (not just the final result).
EXPLAIN ANALYZE
SELECT region, COUNT(*) AS orders,
       SUM(quantity * unit_price) AS gross_revenue
FROM read_parquet('data/sales.parquet')
WHERE order_ts >= TIMESTAMP '2025-10-01 00:00:00'
  AND order_ts < TIMESTAMP '2025-12-01 00:00:00'
GROUP BY region;

-- 5. Useful SQL analytics: ranking products within each region.
WITH product_revenue AS (
    SELECT region, product_id,
           SUM(quantity * unit_price * (1 - discount)) AS revenue
    FROM sales
    WHERE status = 'completed'
    GROUP BY region, product_id
)
SELECT region, product_id, ROUND(revenue, 2) AS revenue,
       ROW_NUMBER() OVER (PARTITION BY region ORDER BY revenue DESC) AS position
FROM product_revenue
QUALIFY position <= 3
ORDER BY region, position;

-- 6. Transaction and rollback.
CREATE OR REPLACE TABLE inventory (sku VARCHAR PRIMARY KEY, quantity INTEGER);
INSERT INTO inventory VALUES ('A-100', 10), ('B-200', 5);
BEGIN TRANSACTION;
UPDATE inventory SET quantity = quantity - 3 WHERE sku = 'A-100';
SELECT * FROM inventory ORDER BY sku; -- temporarily shows 7 for A-100
ROLLBACK;
SELECT * FROM inventory ORDER BY sku; -- shows 10 again

-- 7. Optional v2.0 feature: semi-structured JSON-like values via VARIANT.
SELECT
    '{"user":{"id":42,"tags":["a","b"]}}'::JSON::VARIANT AS payload;

-- 8. Optional: create a feature dataset for downstream ML workflows.
COPY (
    SELECT order_id, customer_id, product_id, region, channel,
           EXTRACT(DOW FROM order_ts) AS day_of_week,
           EXTRACT(HOUR FROM order_ts) AS hour_of_day,
           quantity, unit_price, discount,
           CASE WHEN status = 'completed' THEN 1 ELSE 0 END AS target_completed
    FROM sales
) TO 'data/ml_features.parquet' (FORMAT PARQUET, COMPRESSION ZSTD);
