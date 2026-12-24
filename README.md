# Performance of pandas, Polars and DuckDB on Low-Memory Computers

An experimental comparison of three Python data processing tools (pandas, Polars and DuckDB) on
18.9 million real air quality readings from India. The study measures execution time and peak memory
as data size grows, and finds the smallest memory limit at which each tool can still complete the same workload.

## Research questions
- **RQ1:** How do execution time and peak memory scale with data size (1 M, 5 M and 18.9 M rows)?
- **RQ2:** What is the smallest memory limit at which each tool still completes the workload?
- **RQ3:** How does the file format (CSV vs Parquet) affect RQ1 and RQ2?

## Dataset
Central Pollution Control Board (CPCB) continuous ambient air quality data for 2025: 15-minute readings
from 561 stations in 291 cities across 32 states and union territories (18,873,362 rows). Seven columns are used:
station, state, city, timestamp, PM2.5, PM10 and NO2. Random samples of 1 M and 5 M rows (seed 42) and the
full dataset are each stored as CSV and Parquet.

## Workloads
Each workload is implemented in all three tools, and all implementations produce identical results.

| Workload | Description |
|---|---|
| **W1: Hourly PM2.5** | Drop missing readings, convert UTC to Indian Standard Time, then aggregate count, mean and maximum PM2.5 by state, city and hour |
| **W2: Exceedance days** | Compute the daily mean PM2.5 per station, then count per city the station-days above the national 24-hour standard of 60 µg/m³ |

## Experimental setup
| | Experiment 1: scaling | Experiment 2: memory limits |
|---|---|---|
| Data size | 1 M, 5 M, 18.9 M rows | 18.9 M rows |
| Memory limit | none | 4 GB, 2 GB, 1 GB, 512 MB, 256 MB |
| Formats | CSV, Parquet | CSV, Parquet |
| Repetitions | 5 | 3 |
| Total runs | 180 | 180 |

- Each run is a fresh Python process, and runs are executed in randomized order. Import time is excluded.
- Memory limits are enforced with Linux control groups (`systemd-run`, `MemoryMax`, swap disabled). A run that exceeds its limit is terminated and recorded as out of memory.
- Time is measured with `time.perf_counter`, and peak memory as the process high-water mark (`VmHWM`).
- All tools use default settings. The answer tables of all tools are compared after every experiment.
- Environment: Linux virtual machine, 4 vCPUs, 6.8 GB RAM, Python 3.14.4, pandas 3.1.2, Polars 2.2.0, DuckDB 2.0.1, PyArrow 26.0.1 (`results/machine.json`).

![Architecture](docs/architecture.png)

## Results

### Experiment 1: full dataset (18.9 M rows), no memory limit, median of 5 runs
| Tool | W1 CSV | W1 Parquet | W2 CSV | W2 Parquet | Peak memory |
|---|---|---|---|---|---|
| pandas | 8.68 s | 6.20 s | 12.78 s | 10.18 s | 2,881–3,521 MB |
| Polars | **1.49 s** | **0.37 s** | **1.59 s** | **0.51 s** | 254–755 MB |
| DuckDB | 2.39 s | 0.75 s | 2.56 s | 0.90 s | **111–457 MB** |

![Execution time](results/graph_time.png)
![Peak memory](results/graph_memory.png)

### Experiment 2: full dataset under memory limits
| Memory limit | pandas | Polars | DuckDB |
|---|---|---|---|
| 4 GB | completed | completed | completed |
| 2 GB, 1 GB | out of memory | completed | completed |
| 512 MB | out of memory | Parquet: completed; CSV: out of memory | completed |
| 256 MB | out of memory | Parquet: completed (W2: 2 of 3 runs); CSV: out of memory | completed |

![Memory limits](results/graph_memory_limits.png)

### Key findings
1. **Polars was the fastest in every configuration:** 5–20 times faster than pandas on the full dataset.
2. **DuckDB had the lowest peak memory in every configuration**, and was the only tool to complete every run at 256 MB, with little slowdown.
3. **pandas required more than 2 GB** for this workload and failed at every limit of 2 GB or less.
4. **Parquet was faster than CSV for all tools.** For pandas, however, Parquet raised peak memory.

## Implementation notes
- **CSV timestamp parsing:** Polars is substantially faster with an explicit format, while pandas is faster with automatic detection. Each tool uses its own faster default.
- **Time zones:** timestamps are stored in UTC. DuckDB applies the session time zone to `TIMESTAMP WITH TIME ZONE`, so the session is set to UTC before converting to IST, keeping all tools consistent.
- **CSV type inference:** Polars infers types from the first rows. The full CSV begins with missing PM2.5 values, which caused a string type to be inferred. PM2.5 is therefore declared as a float in all tools.
- **Floating-point boundary:** nine daily means are exactly 60 µg/m³, and summation order made the tools disagree at the threshold. Exceedance is defined as greater than 60 + 1e-9.

## Limitations
- Results come from a single virtual machine, one year of data and two workloads.
- Only default configurations were tested. Tuned settings (for example, Polars streaming or DuckDB memory settings) may change the results.
- Input files were likely in the operating system's page cache, so cold reads from disk are not measured.
- `VmHWM` includes file-backed pages, which the kernel can reclaim under pressure. This is why a peak slightly above the limit can appear for a run that completed.
- Run-to-run variation: on the full dataset the slowest repetition took up to 1.9 times as long as the fastest, and up to 3.4 times for the shortest runs (1 M rows, tenths of a second). Medians are reported.

## Repository structure
| Path | Contents |
|---|---|
| `prepare_data.py` | Creates the sampled CSV and Parquet files |
| `pipelines.py` | The two workloads in pandas, Polars and DuckDB |
| `benchmark.py` | Experiment runner: process isolation, memory limits, answer check |
| `make_graph.py` | Figures and summary tables |
| `docs/` | Literature review, method plan, architecture diagram |
| `results/` | Raw runs, summaries, figures, environment details and logs |

## Reproducing the results
Requires Linux with systemd (for the memory limits).
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
mkdir -p data results
curl -L -o data/cpcb_2025.parquet https://github.com/Vonter/india-cpcb-aqi/releases/download/dataset/cpcb-air-quality-2025.parquet
.venv/bin/python prepare_data.py
.venv/bin/python benchmark.py scaling
.venv/bin/python benchmark.py memory
.venv/bin/python make_graph.py
```

## Data attribution
Air quality data: Central Pollution Control Board (CPCB), Government of India, compiled by the
[india-cpcb-aqi](https://github.com/Vonter/india-cpcb-aqi) project under the
[Open Database License (ODbL 1.0)](https://opendatacommons.org/licenses/odbl/1-0/). The raw data is not
redistributed in this repository.
