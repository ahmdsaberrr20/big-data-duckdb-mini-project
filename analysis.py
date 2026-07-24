"""
Big-data-style analytics on a 1.07M-row transaction log using DuckDB.

DuckDB queries the raw CSV directly with a columnar, vectorized engine instead of
loading the whole file into row-oriented pandas memory first -- the same class of
tool (alongside BigQuery/Spark) used when a dataset is too large or too slow to
comfortably work with in plain pandas. This script also times one query in DuckDB
vs. pandas on the same file to show why that matters in practice.
"""
import time
import duckdb
import pandas as pd

CSV = "raw/online_retail_II.csv"
con = duckdb.connect()

print(f"=== Dataset: {CSV} ===")
row_count = con.execute(f"SELECT COUNT(*) FROM read_csv_auto('{CSV}')").fetchone()[0]
print(f"Rows: {row_count:,}\n")

queries = {
    "revenue_by_country": f"""
        SELECT
            Country AS country,
            ROUND(SUM(Quantity * Price), 2) AS revenue,
            COUNT(DISTINCT Invoice) AS orders
        FROM read_csv_auto('{CSV}')
        WHERE Quantity > 0 AND Price > 0
        GROUP BY Country
        ORDER BY revenue DESC
        LIMIT 10
    """,
    "monthly_revenue_trend": f"""
        SELECT
            strftime(CAST(InvoiceDate AS TIMESTAMP), '%Y-%m') AS month,
            ROUND(SUM(Quantity * Price), 2) AS revenue,
            COUNT(DISTINCT Invoice) AS orders
        FROM read_csv_auto('{CSV}')
        WHERE Quantity > 0 AND Price > 0
        GROUP BY month
        ORDER BY month
    """,
    "top_customers": f"""
        SELECT
            "Customer ID" AS customer_id,
            ROUND(SUM(Quantity * Price), 2) AS total_spent,
            COUNT(DISTINCT Invoice) AS orders
        FROM read_csv_auto('{CSV}')
        WHERE Quantity > 0 AND Price > 0 AND "Customer ID" IS NOT NULL
        GROUP BY customer_id
        ORDER BY total_spent DESC
        LIMIT 15
    """,
    "cancelled_orders_impact": f"""
        SELECT
            COUNT(*) AS cancelled_line_items,
            ROUND(SUM(Quantity * Price), 2) AS cancelled_value
        FROM read_csv_auto('{CSV}')
        WHERE Invoice LIKE 'C%'
    """,
}

import os
os.makedirs("results", exist_ok=True)

for name, sql in queries.items():
    df = con.execute(sql).df()
    df.to_csv(f"results/{name}.csv", index=False)
    print(f"=== {name} ===")
    print(df.head(5).to_string(index=False))
    print()

# --- Performance comparison: DuckDB vs. pandas for the same aggregation ---
print("=== Performance: DuckDB vs. pandas (revenue by country) ===")

start = time.perf_counter()
con.execute(queries["revenue_by_country"]).df()
duckdb_time = time.perf_counter() - start

start = time.perf_counter()
raw = pd.read_csv(CSV, encoding="latin1")
raw = raw[(raw["Quantity"] > 0) & (raw["Price"] > 0)]
raw["revenue"] = raw["Quantity"] * raw["Price"]
raw.groupby("Country")["revenue"].sum().sort_values(ascending=False).head(10)
pandas_time = time.perf_counter() - start

print(f"DuckDB (queries CSV directly): {duckdb_time:.2f}s")
print(f"pandas (loads full file into memory first): {pandas_time:.2f}s")

with open("results/performance_comparison.txt", "w") as f:
    f.write(f"DuckDB:  {duckdb_time:.2f}s\npandas:  {pandas_time:.2f}s\n")
