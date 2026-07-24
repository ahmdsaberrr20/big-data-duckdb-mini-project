# Big Data Mini-Project — DuckDB on 1M+ Transactions

A mini-project for my Big Data Analytics specialization: analyzing a 1,067,371-row
UK e-commerce transaction log with [DuckDB](https://duckdb.org/) instead of plain
pandas, and measuring why that choice matters as row counts grow.

**Dataset:** [Online Retail II (UCI)](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci)
(Kaggle, `mashlyn/online-retail-ii-uci`) — invoice-level transactions for a UK-based
online retailer, Dec 2009–Dec 2011.

## Why DuckDB

DuckDB is an embedded, columnar, vectorized SQL engine — the same category of tool
as BigQuery or Spark, but running locally with no cluster or JVM required. It can
query a CSV directly off disk rather than first loading the entire file into
row-oriented memory the way `pandas.read_csv` does, which is where the performance
gap below comes from. At this project's scale (1M rows) that gap is already
noticeable; it widens further as data grows past what comfortably fits in memory.

## Queries — [`analysis.py`](analysis.py)

- **Revenue by country** — the UK dominates at £17.87M, more than 25x the next
  market (Ireland at £664k), confirming this is fundamentally a domestic retailer
  with a small export tail.
- **Monthly revenue trend** — visible month-to-month volatility with no single
  dominant seasonal spike in the sampled window, unlike a typical US retail
  calendar.
- **Top customers by spend** — highly concentrated: the top customer alone
  accounts for £608k, and the top 15 customers span from £608k down to under
  £100k, suggesting a small number of wholesale/bulk accounts alongside the
  long tail of regular consumers.
- **Cancelled order impact** — 19,494 line items were cancellations (`Invoice`
  starting with `C`), representing **-£1.53M** in reversed revenue — material
  enough that any top-line revenue figure needs to explicitly account for it.

Full results for each query are in [`results/`](results/).

## Performance: DuckDB vs. pandas

Same aggregation (`revenue by country`), same file, measured with `time.perf_counter()`:

| Engine | Time |
|---|---|
| DuckDB (queries CSV directly) | **0.15s** |
| pandas (loads full file into memory first) | 1.20s |

DuckDB completed the query roughly **8x faster** by scanning the CSV directly
instead of materializing the whole file as a pandas DataFrame first. See
[`results/performance_comparison.txt`](results/performance_comparison.txt).

## Reproduce locally

The raw CSV (~90MB) isn't committed to keep this repo lightweight — download it first:

```bash
pip install -r requirements.txt
kaggle datasets download -d mashlyn/online-retail-ii-uci -p raw --unzip
python analysis.py
```
