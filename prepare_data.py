"""Make test files: the same random trips saved as CSV and as Parquet."""
import os
import polars as pl

SIZES = {"100k": 100_000, "1m": 1_000_000, "full": None}

trips = pl.read_parquet("data/yellow_2025-01.parquet")
for name, rows in SIZES.items():
    part = trips if rows is None else trips.sample(rows, seed=42)
    part.write_parquet(f"data/trips_{name}.parquet")
    part.write_csv(f"data/trips_{name}.csv", datetime_format="%Y-%m-%d %H:%M:%S")
    for ext in ("csv", "parquet"):
        mb = os.path.getsize(f"data/trips_{name}.{ext}") / 1e6
        print(f"{name:5} {ext:8} {part.height:>9,} rows {mb:8.1f} MB")
