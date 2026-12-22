# Performance of pandas, Polars and DuckDB on Low-Memory Computers

Two real data jobs, written in pandas, Polars and DuckDB, run on India's 2025 air quality readings
(18.9 million rows). We measure time, peak memory, and whether each tool still finishes when memory is limited.

## Files
| File | What it does |
|---|---|
| `prepare_data.py` | Makes the test files: 1 million, 5 million and 18.9 million rows, as CSV and Parquet |
| `pipelines.py` | The two jobs, each written in pandas, Polars and DuckDB |
| `benchmark.py` | Runs the tests in random order, with or without a memory limit, and checks all tools give the same answer |
| `make_graph.py` | Draws the 3 graphs and writes the summary tables |
| `results/` | `runs_*.csv` (every run), `summary_*.csv` (medians), `graph_*.png`, `machine.json`, logs |

## The two jobs
1. **Hourly PM2.5:** remove missing readings, change UTC to Indian time, then for every state, city and hour find the number of readings and the average and highest PM2.5.
2. **Bad-air days:** average PM2.5 for every station and day, then for every city count the station-days above India's daily limit of 60 µg/m³.

## How to run (Linux)
```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
mkdir -p data results
curl -L -o data/cpcb_2025.parquet https://github.com/Vonter/india-cpcb-aqi/releases/download/dataset/cpcb-air-quality-2025.parquet
.venv/bin/python prepare_data.py
.venv/bin/python benchmark.py scaling     # no memory limit, 3 sizes, 5 repeats (180 runs)
.venv/bin/python benchmark.py memory      # full data, 4 GB to 256 MB, 3 repeats (180 runs)
.venv/bin/python make_graph.py
```
The memory test uses `systemd-run` (Linux control groups) to limit memory, with swap turned off.

## Results
**Experiment 1: full data (18.9 million rows), no memory limit, median of 5 runs**

| Tool | Job 1 CSV | Job 1 Parquet | Job 2 CSV | Job 2 Parquet | Peak memory |
|---|---|---|---|---|---|
| pandas | 8.68 s | 6.20 s | 12.78 s | 10.18 s | 2,881–3,521 MB |
| Polars | **1.49 s** | **0.37 s** | **1.59 s** | **0.51 s** | 254–755 MB |
| DuckDB | 2.39 s | 0.75 s | 2.56 s | 0.90 s | **111–457 MB** |

- Polars was the fastest in every test: 5 to 20 times faster than pandas on the full data.
- DuckDB used the least memory in every test. On Parquet it needed about 110–150 MB, against 3,200–3,500 MB for pandas.
- Parquet was faster than CSV for all tools. pandas, however, used more memory with Parquet.

**Experiment 2: full data with a memory limit, 3 runs each**

| Memory allowed | pandas | Polars | DuckDB |
|---|---|---|---|
| 4 GB | finished | finished | finished |
| 2 GB, 1 GB | out of memory | finished | finished |
| 512 MB | out of memory | finished on Parquet, out of memory on CSV | finished |
| 256 MB | out of memory | Parquet: finished except 1 of 3 runs of Job 2; CSV: out of memory | finished |

- **pandas needs more than 2 GB** for this data and stopped at every limit of 2 GB or lower.
- **DuckDB finished every run, even with 256 MB**, and was only slightly slower than without a limit.
- **Polars sits in between:** fine from 1 GB up, but on CSV it needs more than 512 MB.
- All tools that finished gave exactly the same answers.

![time](results/graph_time.png)
![memory](results/graph_memory.png)
![memory limits](results/graph_memory_limits.png)

## Problems found and fixed (worth mentioning)
1. **Reading dates from CSV:** Polars is much faster when told the date format, and pandas is faster when it detects it itself. Each tool uses its own fastest normal way.
2. **Time zones:** the times are UTC. DuckDB also applied the computer's time zone, shifting hours twice. All tools now convert UTC to Indian time the same way.
3. **Column types:** Polars guesses CSV column types from the first rows. The full file starts with empty PM2.5 values, so Polars treated PM2.5 as text. All tools are now told PM2.5 is a number.
4. **Averages of exactly 60:** tools add numbers in a different order, so tiny rounding differences decided whether a day was "above 60". "Above" now means above 60 + 0.000000001.

## Limits
- One computer: Linux virtual machine, 4 cores, 6.8 GB RAM (details in `results/machine.json`). Other computers may give different numbers.
- One year of data and two jobs. Every tool was used with its default settings.
- Times vary between runs: the slowest run was up to about 1.9 times the fastest. We report medians.
- Files were probably already in the system's file cache, so the first slow read from disk is not measured.
- Peak memory (VmHWM) also counts parts of the input file loaded into memory. This is why Polars can show about 290 MB while finishing under a 256 MB limit: Linux can free those file pages when needed.

## Data credit
India air quality data: Central Pollution Control Board (CPCB), collected by the
[india-cpcb-aqi](https://github.com/Vonter/india-cpcb-aqi) project, Open Database License (ODbL 1.0).
