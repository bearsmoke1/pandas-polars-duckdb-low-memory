# Code: pandas vs Polars vs DuckDB

| File | What it does |
|---|---|
| `prepare_data.py` | Makes the test files: 100,000, 1 million and 3.48 million trips, as CSV and Parquet |
| `pipelines.py` | The same job written in pandas, Polars and DuckDB |
| `benchmark.py` | Runs everything 5 times in random order, saves time and memory, checks all answers match |
| `make_graph.py` | Draws `results/graph.png` and writes `results/summary.csv` |

## How to run (Linux)
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
mkdir -p data results
curl -L -o data/yellow_2025-01.parquet https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet
curl -L -o data/zones.csv https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
.venv/bin/python prepare_data.py
.venv/bin/python benchmark.py 5
.venv/bin/python make_graph.py
```

## First results (3.48 million trips, median of 5 runs)
| Tool | CSV time | CSV memory | Parquet time | Parquet memory |
|---|---|---|---|---|
| pandas | 2.75 s | 672 MB | 1.69 s | 978 MB |
| Polars | 0.86 s | 591 MB | 0.38 s | 251 MB |
| DuckDB | 1.70 s | 332 MB | 0.37 s | 198 MB |

All three tools gave the same answer on every file.

![graph](results/graph.png)

## Limits to mention
- One computer (4 cores, 6.8 GB RAM, Linux virtual machine), one month of data, one job.
- Times change between runs. On the largest Parquet file Polars and DuckDB are too close to name a winner.
- Files may already be in the system's memory cache, so this does not measure a slow first read from disk.
- The way dates are read from CSV changes the time a lot. Each tool uses its own fastest normal way; see the note in `pipelines.py`.
