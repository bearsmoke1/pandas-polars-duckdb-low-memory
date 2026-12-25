# Method Plan

**Title:** Performance of pandas, Polars and DuckDB on Low-Memory Computers: An Experimental Study

## 1. Problem
Many students, small offices and government departments analyse data on computers with only 4–8 GB of RAM.
pandas is the most common Python tool for this, but it loads all the data into memory. Newer tools, Polars and DuckDB,
say they are faster and use less memory. There is little clear, measured evidence of **how much memory each tool
really needs, and when it stops working**, on large real data.

## 2. Research questions
- **RQ1:** How do the speed and memory use of pandas, Polars and DuckDB change as the data grows from 1 to 18.9 million rows?
- **RQ2:** What is the smallest amount of memory with which each tool still finishes the same job?
- **RQ3:** Does storing data as Parquet instead of CSV change the answers to RQ1 and RQ2?

## 3. Hypotheses
- **H1:** pandas uses the most memory and is the first to fail when memory is limited.
- **H2:** DuckDB uses the least memory, because it processes data in pieces instead of loading everything.
- **H3:** All tools are faster with Parquet than with CSV.

## 4. Objectives
1. Write two realistic data jobs in all three tools, giving exactly the same answers.
2. Measure time and peak memory at three data sizes.
3. Find the memory limit at which each tool fails.
4. Give practical advice on which tool to use on low-memory computers.

## 5. Dataset
- **Source:** Central Pollution Control Board (CPCB), India: air quality readings for 2025, every 15 minutes from 561 stations in 291 cities across 32 states and union territories.
- **Access:** the open india-cpcb-aqi project (GitHub), Open Database License.
- **Size:** 18,873,362 rows. We keep 7 columns: station, state, city, time, PM2.5, PM10, NO2.
- **Test files:** random samples of 1 million and 5 million rows, plus the full data, each saved as CSV and Parquet. That gives 6 files, from 13 MB to 1.18 GB.
- **Why this data:** it is large and real, has missing values and messy details (UTC times, blank values), and is not one of the usual US benchmark datasets.

## 6. Tools and setup
| Item | Detail |
|---|---|
| Tools compared | pandas 3.1.2 (baseline), Polars 2.2.0, DuckDB 2.0.1 |
| Language | Python 3.14 |
| Computer | Linux virtual machine, 4 CPU cores, 6.8 GB RAM |
| Memory limits | Linux control groups (`systemd-run`, MemoryMax, swap off) |
| Graphs | matplotlib |
| Version control | Git |

## 7. The two jobs
1. **Hourly PM2.5:** remove missing readings, convert UTC to Indian time, then for every state, city and hour find the number of readings and the average and highest PM2.5.
2. **Bad-air days:** average PM2.5 per station per day, then count per city the station-days above India's daily standard of 60 µg/m³.

## 8. Experiment design
| | Experiment 1: scaling | Experiment 2: memory limits |
|---|---|---|
| Data sizes | 1 M, 5 M, 18.9 M rows | 18.9 M rows only |
| Memory limit | none | 4 GB, 2 GB, 1 GB, 512 MB, 256 MB |
| File types | CSV, Parquet | CSV, Parquet |
| Repeats | 5 | 3 |
| Runs | 180 | 180 |

**Fairness rules**
- Same data, same jobs and same computer for every tool.
- Each run is a new Python process, so one run cannot speed up or slow down the next.
- Run order is random, so no tool always goes first.
- Library import time is not counted.
- Each tool uses its default settings and its own normal, fastest way of reading CSV dates.
- All tools are told that PM2.5 is a number.

## 9. Metrics
| Metric | How it is measured |
|---|---|
| Time | Seconds from the start of the job to the saved answer (`time.perf_counter`) |
| Peak memory | Highest memory used by the process (Linux `VmHWM`) |
| Finished | Finished, or stopped by Linux for using too much memory |
| Correctness | The answer tables of all tools are compared and must match |

We report the **median** of the repeats. For Experiment 2, we report how many repeats finished.

## 10. Architecture
![architecture](architecture.png)

## 11. Expected outputs
- 3 graphs: time vs data size, memory vs data size, and a memory-limit grid.
- Summary tables of medians.
- Practical advice: which tool to use for which memory size.
- A 6–8 page IEEE-format paper and a presentation.

## 12. Limitations, known in advance
- One computer and one dataset, so the numbers may differ on other machines.
- Default settings only. Tuned settings might change the results.
- Files may already be in the system's file cache, so the first read from disk is not measured.
