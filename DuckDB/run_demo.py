#!/usr/bin/env python3
"""Offline, reproducible DuckDB 2.0.1 classroom demo.

Creates a deterministic synthetic retail dataset, queries CSV directly,
converts it to Parquet, measures comparable scans, explains a query plan,
joins dimensions, uses a window function, demonstrates transaction rollback,
and exports ML-ready features.

Usage:
    python run_demo.py --rows 500000 --force
    python run_demo.py --rows 500000
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

try:
    import duckdb
except ImportError as exc:  # pragma: no cover - depends on user environment
    raise SystemExit(
        "DuckDB is not installed. Activate your virtual environment and run:\n"
        "  python -m pip install -r requirements.txt"
    ) from exc

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CSV_PATH = DATA_DIR / "sales.csv"
PARQUET_PATH = DATA_DIR / "sales.parquet"
DB_PATH = DATA_DIR / "retail_demo.duckdb"
FEATURES_PATH = DATA_DIR / "ml_features.parquet"

REGIONS = ("North", "South", "East", "West", "Central")
CHANNELS = ("Web", "Mobile", "Store", "Partner")
STATUSES = ("completed", "completed", "completed", "shipped", "cancelled")


def sql_string(value: str | Path) -> str:
    """Return a SQL single-quoted string literal with escaped apostrophes."""
    return "'" + str(value).replace("'", "''") + "'"


def generate_csv(path: Path, rows: int, force: bool = False) -> None:
    if path.exists() and not force:
        print(f"[1/8] CSV already exists: {path} ({path.stat().st_size / 1_000_000:.1f} MB)")
        return

    path.parent.mkdir(parents=True, exist_ok=True)
    start = datetime(2025, 1, 1)
    rows_per_day = max(1, rows // 365)
    started = time.perf_counter()

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "order_id", "order_ts", "customer_id", "product_id", "region",
            "channel", "quantity", "unit_price", "discount", "status"
        ])
        for i in range(rows):
            # Dates are mostly ordered. This makes the Parquet row-group pruning
            # experiment easier to explain; other attributes are deterministic.
            day_offset = min(364, i // rows_per_day)
            minute_offset = (i * 37) % 1440
            second_offset = (i * 13) % 60
            order_ts = start + timedelta(
                days=day_offset, minutes=minute_offset, seconds=second_offset
            )
            customer_id = (i * 7919) % 50_000 + 1
            product_id = (i * 37) % 60 + 1
            region = REGIONS[(i // 5) % len(REGIONS)]
            channel = CHANNELS[(i // 17) % len(CHANNELS)]
            quantity = (i * 7) % 5 + 1
            unit_price = 12.50 + ((i * 29) % 18_000) / 100.0
            discount = (0.00, 0.05, 0.10, 0.15)[(i // 11) % 4]
            status = STATUSES[(i // 23) % len(STATUSES)]
            writer.writerow([
                i + 1,
                order_ts.strftime("%Y-%m-%d %H:%M:%S"),
                customer_id,
                product_id,
                region,
                channel,
                quantity,
                f"{unit_price:.2f}",
                f"{discount:.2f}",
                status,
            ])

    elapsed = time.perf_counter() - started
    print(
        f"[1/8] Generated {rows:,} rows in {elapsed:.1f}s: "
        f"{path} ({path.stat().st_size / 1_000_000:.1f} MB)"
    )


def print_heading(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def show_rows(rows: list[tuple[Any, ...]], headers: tuple[str, ...] | None = None) -> None:
    if headers:
        print(" | ".join(headers))
        print("-+-".join("-" * len(h) for h in headers))
    for row in rows:
        print(" | ".join(str(value) for value in row))


def time_query(con: duckdb.DuckDBPyConnection, query: str, repetitions: int = 4) -> list[float]:
    # One warm-up, then repeated measurements. These are classroom measurements,
    # not a controlled benchmark: filesystem cache and laptop load affect results.
    con.execute(query).fetchall()
    results: list[float] = []
    for _ in range(repetitions):
        started = time.perf_counter()
        con.execute(query).fetchall()
        results.append(time.perf_counter() - started)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the DuckDB classroom demo.")
    parser.add_argument("--rows", type=int, default=500_000, help="number of synthetic sales rows")
    parser.add_argument("--force", action="store_true", help="regenerate CSV and Parquet files")
    parser.add_argument("--prepare-only", action="store_true", help="generate files and database, then exit")
    args = parser.parse_args()

    if args.rows < 10_000:
        parser.error("Use at least 10,000 rows so the analytical queries are meaningful.")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print_heading("DUCKDB — OFFLINE CLASSROOM DEMO")
    print(f"DuckDB Python package: {duckdb.__version__}")
    print(f"Data rows requested: {args.rows:,}")

    # 1. Generate or reuse a reproducible local dataset.
    generate_csv(CSV_PATH, args.rows, force=args.force)
    csv_sql = sql_string(CSV_PATH)
    parquet_sql = sql_string(PARQUET_PATH)
    features_sql = sql_string(FEATURES_PATH)

    con = duckdb.connect(str(DB_PATH))
    con.execute("SET threads = 4")

    # 2. Query a file directly — no CREATE TABLE / import step is necessary.
    print_heading("[2/8] SQL DIRECTLY OVER CSV")
    direct_csv_query = f"""
        SELECT
            region,
            channel,
            COUNT(*) AS order_rows,
            ROUND(SUM(quantity * unit_price * (1 - discount)), 2) AS revenue
        FROM read_csv_auto({csv_sql}, header = true)
        WHERE status = 'completed'
        GROUP BY region, channel
        ORDER BY revenue DESC
    """
    print("Query: count orders and revenue by region/channel, filtering completed sales.")
    show_rows(
        con.execute(direct_csv_query).fetchall(),
        ("region", "channel", "order_rows", "revenue"),
    )

    # 3. Convert CSV to compressed columnar Parquet.
    print_heading("[3/8] CSV -> PARQUET")
    if PARQUET_PATH.exists() and not args.force:
        print(f"Reusing existing Parquet file: {PARQUET_PATH}")
    else:
        con.execute(
            f"COPY (SELECT * FROM read_csv_auto({csv_sql}, header = true)) "
            f"TO {parquet_sql} (FORMAT PARQUET, COMPRESSION ZSTD)"
        )
        print(f"Created: {PARQUET_PATH}")
    csv_mb = CSV_PATH.stat().st_size / 1_000_000
    parquet_mb = PARQUET_PATH.stat().st_size / 1_000_000
    print(f"CSV:     {csv_mb:.2f} MB")
    print(f"Parquet: {parquet_mb:.2f} MB")
    print(f"Observed size ratio (CSV / Parquet): {csv_mb / max(parquet_mb, 0.0001):.2f}x")
    print("This is a property of this generated dataset and compression, not a universal ratio.")

    # 4. Compare like-for-like scans over CSV and Parquet.
    print_heading("[4/8] COMPARABLE CSV VS PARQUET QUERY")
    csv_bench_query = f"""
        SELECT region, COUNT(*) AS n, ROUND(SUM(quantity * unit_price), 2) AS gross
        FROM read_csv_auto({csv_sql}, header = true)
        WHERE order_ts >= TIMESTAMP '2025-10-01 00:00:00'
          AND order_ts <  TIMESTAMP '2025-12-01 00:00:00'
          AND status = 'completed'
        GROUP BY region ORDER BY region
    """
    parquet_bench_query = f"""
        SELECT region, COUNT(*) AS n, ROUND(SUM(quantity * unit_price), 2) AS gross
        FROM read_parquet({parquet_sql})
        WHERE order_ts >= TIMESTAMP '2025-10-01 00:00:00'
          AND order_ts <  TIMESTAMP '2025-12-01 00:00:00'
          AND status = 'completed'
        GROUP BY region ORDER BY region
    """
    csv_times = time_query(con, csv_bench_query)
    parquet_times = time_query(con, parquet_bench_query)
    print(f"CSV timings, seconds:     {[round(x, 4) for x in csv_times]}")
    print(f"Parquet timings, seconds: {[round(x, 4) for x in parquet_times]}")
    print(f"CSV median:     {statistics.median(csv_times):.4f}s")
    print(f"Parquet median: {statistics.median(parquet_times):.4f}s")
    print("Interpretation: same SQL result; Parquet can skip irrelevant columns/row groups.")
    print("Do not present one laptop run as a universal benchmark.")

    # 5. Persist typed tables and add dimension tables for realistic joins.
    print_heading("[5/8] PERSISTENT DATABASE, DIMENSION TABLES AND JOIN")
    con.execute(f"CREATE OR REPLACE TABLE sales AS SELECT * FROM read_parquet({parquet_sql})")
    con.execute("""
        CREATE OR REPLACE TABLE products AS
        SELECT
            i::INTEGER AS product_id,
            CASE
                WHEN i % 5 = 0 THEN 'Electronics'
                WHEN i % 5 = 1 THEN 'Home'
                WHEN i % 5 = 2 THEN 'Sports'
                WHEN i % 5 = 3 THEN 'Books'
                ELSE 'Beauty'
            END AS category,
            'Product ' || LPAD(i::VARCHAR, 3, '0') AS product_name
        FROM range(1, 61) AS t(i)
    """)
    con.execute("""
        CREATE OR REPLACE TABLE customers AS
        SELECT
            i::INTEGER AS customer_id,
            CASE
                WHEN i % 4 = 0 THEN 'Enterprise'
                WHEN i % 4 = 1 THEN 'SMB'
                WHEN i % 4 = 2 THEN 'Consumer'
                ELSE 'Student'
            END AS segment
        FROM range(1, 50001) AS t(i)
    """)
    join_query = """
        SELECT
            p.category,
            c.segment,
            s.region,
            COUNT(*) AS orders,
            ROUND(SUM(s.quantity * s.unit_price * (1 - s.discount)), 2) AS revenue
        FROM sales AS s
        JOIN products AS p USING (product_id)
        JOIN customers AS c USING (customer_id)
        WHERE s.status = 'completed'
        GROUP BY p.category, c.segment, s.region
        ORDER BY revenue DESC
        LIMIT 10
    """
    show_rows(
        con.execute(join_query).fetchall(),
        ("category", "segment", "region", "orders", "revenue"),
    )

    if args.prepare_only:
        con.close()
        print("\nPreparation complete. CSV, Parquet and persistent DuckDB database are ready.")
        return

    # 6. Window functions and plan inspection.
    print_heading("[6/8] WINDOW FUNCTION + EXPLAIN ANALYZE")
    ranking_query = """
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
        ORDER BY region, position
    """
    show_rows(
        con.execute(ranking_query).fetchall(),
        ("region", "product_id", "revenue", "position"),
    )
    plan_query = f"""
        SELECT region, COUNT(*) AS n, SUM(quantity * unit_price) AS gross
        FROM read_parquet({parquet_sql})
        WHERE order_ts >= TIMESTAMP '2025-10-01 00:00:00'
          AND order_ts <  TIMESTAMP '2025-12-01 00:00:00'
          AND status = 'completed'
        GROUP BY region
    """
    plan_rows = con.execute("EXPLAIN ANALYZE " + plan_query).fetchall()
    for row in plan_rows:
        if len(row) > 1:
            print(row[-1])
        else:
            print(row[0])

    # 7. Demonstrate transaction rollback.
    print_heading("[7/8] TRANSACTION: BEGIN / UPDATE / ROLLBACK")
    con.execute("CREATE OR REPLACE TABLE inventory (sku VARCHAR PRIMARY KEY, quantity INTEGER)")
    con.execute("INSERT INTO inventory VALUES ('A-100', 10), ('B-200', 5)")
    print("Before transaction:", con.execute("SELECT * FROM inventory ORDER BY sku").fetchall())
    con.execute("BEGIN TRANSACTION")
    con.execute("UPDATE inventory SET quantity = quantity - 3 WHERE sku = 'A-100'")
    print("Inside transaction:", con.execute("SELECT * FROM inventory ORDER BY sku").fetchall())
    con.execute("ROLLBACK")
    print("After ROLLBACK:", con.execute("SELECT * FROM inventory ORDER BY sku").fetchall())
    print("The uncommitted update was discarded.")

    # 8. Export a feature table for downstream ML/Python work.
    print_heading("[8/8] PREPARE FEATURES FOR MACHINE LEARNING")
    con.execute(f"""
        COPY (
            SELECT
                order_id,
                customer_id,
                product_id,
                region,
                channel,
                EXTRACT(DOW FROM order_ts) AS day_of_week,
                EXTRACT(HOUR FROM order_ts) AS hour_of_day,
                quantity,
                unit_price,
                discount,
                CASE WHEN status = 'completed' THEN 1 ELSE 0 END AS target_completed
            FROM sales
        ) TO {features_sql} (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    print(f"ML-ready feature file: {FEATURES_PATH}")
    print(f"Feature rows: {con.execute(f'SELECT COUNT(*) FROM read_parquet({features_sql})').fetchone()[0]:,}")
    print("The Parquet file can now be consumed by Python / Pandas / Polars / ML code.")

    con.close()
    print_heading("DEMO COMPLETE")
    print(f"Database: {DB_PATH}")
    print(f"CSV:      {CSV_PATH}")
    print(f"Parquet:  {PARQUET_PATH}")
    print(f"Features: {FEATURES_PATH}")
    print("For a classroom presentation, generate files beforehand and keep this folder local.")


if __name__ == "__main__":
    main()
