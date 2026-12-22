"""Make the test files from India's 2025 air quality readings.

Source: Central Pollution Control Board (CPCB), via the india-cpcb-aqi project
(https://github.com/Vonter/india-cpcb-aqi), Open Database License (ODbL).
Download once:
  curl -L -o data/cpcb_2025.parquet https://github.com/Vonter/india-cpcb-aqi/releases/download/dataset/cpcb-air-quality-2025.parquet

Makes 3 sizes (1 million, 5 million, all 18.9 million rows), each saved as CSV and Parquet.
"""
import os
import polars as pl

KEEP = ["Station ID", "State", "City", "Timestamp", "PM2.5 (µg/m³)", "PM10 (µg/m³)", "NO2 (µg/m³)"]
SIZES = {"1m": 1_000_000, "5m": 5_000_000, "full": None}

rows = pl.read_parquet("data/cpcb_2025.parquet", columns=KEEP)
for name, n in SIZES.items():
    part = rows if n is None else rows.sample(n, seed=42)
    part.write_parquet(f"data/aq_{name}.parquet")
    part.write_csv(f"data/aq_{name}.csv", datetime_format="%Y-%m-%d %H:%M:%S")
    for ext in ("csv", "parquet"):
        mb = os.path.getsize(f"data/aq_{name}.{ext}") / 1e6
        print(f"{name:5} {ext:8} {part.height:>11,} rows {mb:8.1f} MB")
