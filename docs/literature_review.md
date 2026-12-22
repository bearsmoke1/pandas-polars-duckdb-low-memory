# Literature Review

Eight sources on dataframe tools, embedded analytical databases and file formats.
Each row says what the paper did, what it found, what it leaves open, and how we use it.

## Review matrix

| # | Paper | Problem | Method and data | Main finding | What it leaves open | How we use it |
|---|---|---|---|---|---|---|
| 1 | Mozzillo, Zecchini, Gagliardelli, Aslam, Bergamaschi, Simonini. *Evaluation of Dataframe Libraries for Data Preparation on a Single Machine.* EDBT 2025 | Which pandas alternative should a data scientist use on one machine? | Compares pandas with 7 alternatives, including Polars, Modin, Vaex and Spark, on 4 datasets (including NYC taxi). Uses Docker to simulate laptop (8 CPU, 16 GB), workstation and server setups. DuckDB is only tested on the TPC-H queries. | No single tool is best. Polars is generally best for exploration. pandas has the worst scaling and could not finish the full taxi pipeline even on the server setup. DuckDB and Polars came after cuDF on TPC-H. | DuckDB is not in the data-preparation pipelines. The "laptop" is simulated on a 512 GB server. No small memory limits below 16 GB. | Our main reference. We repeat its idea with DuckDB inside the same jobs, under memory limits from 4 GB down to 256 MB. |
| 2 | Raasveldt, Mühleisen. *DuckDB: an Embeddable Analytical Database.* SIGMOD 2019 (demo) | SQLite is popular for in-process data, but no in-process system is built for analytics. | Presents DuckDB's design: columnar, vectorized query engine running inside the host program. Demonstrated against other systems. | DuckDB brings fast analytical SQL into the program itself, without a server. | A 4-page demo with no detailed benchmark, and an old version. | Explains why DuckDB can work with little memory and can read Parquet and CSV directly. |
| 3 | Markovicz, Da Silva, Da Silva, Venier, Oliveira, Matos. *DuckDB: Performance Evaluation Using Parquet, CSV, and JSON Files.* ICCAE 2026 (FAIA vol.) * | How does the file format affect DuckDB's speed and storage? | DuckDB on TPC-H data up to 10 GB, stored as Parquet, CSV and JSON, with cold and warm cache runs. | Parquet runs analytical queries about 90% faster than row-based formats. JSON uses over 10 times more space than Parquet. CSV is very sensitive to caching. | Tests only DuckDB and synthetic TPC-H data. | Supports our CSV vs Parquet comparison. We test the format effect across three tools. |
| 4 | Petersohn, Tang, Durrani, Melik-Adamyan, Gonzalez, Joseph, Parameswaran. *Flexible Rule-Based Decomposition and Metadata Independence in Modin.* PVLDB 15, 2022 | pandas is slow and breaks on large data, but users do not want to leave the pandas API. | Builds Modin, a parallel drop-in replacement for pandas. Tested on NYC taxi data (150 million rows). | Up to 100 times faster than pandas. In one test, Dask DataFrame ran out of memory above 15 million rows. | Focuses on scaling with many cores, not on low-memory computers. Polars and DuckDB are not compared. | Related work: another way to fix pandas' limits. Supports our point that pandas fails on large data. |
| 5 | Petersohn et al. *Towards Scalable Dataframe Systems.* PVLDB 13, 2020 | Why do dataframe systems like pandas scale poorly? | Analyses the pandas API (200+ operators) and proposes a formal dataframe algebra. | Many pandas operators overlap and perform very differently, which makes optimization hard. | A position paper without a benchmark of modern tools. | Background for the Introduction: why pandas uses so much memory. |
| 6 | Rocklin. *Dask: Parallel Computation with Blocked Algorithms and Task Scheduling.* SciPy 2015 | The Python data stack mostly runs on one core and needs data to fit in memory. | Splits data into blocks and runs a graph of small tasks with a memory-aware scheduler. Mainly arrays. | Parallel and out-of-core computation (larger than memory) without rewriting NumPy code. | Mostly arrays, and an old version. Tools now also process data in pieces internally. | Related work: the idea of processing data in pieces to save memory, which DuckDB and Polars also use. |
| 7 | McKinney. *Data Structures for Statistical Computing in Python.* SciPy 2010 | Python lacked good tools for working with statistical tables. | Describes the design of pandas and compares it with R. | pandas gives powerful in-memory table structures for Python. | Designed for data that fits in memory, before multi-core and very large data became common. | The original paper for our baseline tool, explaining why pandas loads everything into memory. |
| 8 | Gaffney, Prammer, Brasfield, Hipp, Kennedy, Patel. *SQLite: Past, Present, and Future.* PVLDB 15, 2022 | How does SQLite compare with DuckDB as analytical work grows? | Benchmarks SQLite and DuckDB on transactional, analytical (SSB) and blob workloads, with 1 GB of memory and one thread. | DuckDB is purpose-built for analytics and outperforms SQLite on OLAP. The authors' changes made SQLite up to 4.2 times faster on SSB. | Databases only, with no dataframe libraries. | Independent evidence of DuckDB's analytical design and of testing under a memory limit. |

\* Paper 3 is summarised from its published abstract. Read the full PDF before citing details beyond it.
Polars has no research paper. We cite its documentation (https://docs.pola.rs).

## Summary of existing work
- **Tools compared:** several papers compare pandas alternatives (1, 4), or databases with each other (2, 8).
- **Memory:** most testing uses large machines or a few fixed machine sizes (1, 4). Paper 8 used a single 1 GB limit, and only for databases.
- **File formats:** Parquet is known to be faster than CSV for DuckDB (3), and papers 1 and 3 report it for other tools.
- **Data:** the benchmarks use TPC-H, NYC taxi or Kaggle datasets (1, 3, 4, 8).

## Research gap
We found no study that:
1. runs **pandas, Polars and DuckDB on the same real jobs**;
2. **keeps cutting the memory allowed** (4 GB down to 256 MB) to find the point where each tool stops working; and
3. uses **large real Indian data**: CPCB air quality, 18.9 million rows.

Our work is a small, practical extension of paper 1. It does not claim to be a new method.

## References (IEEE style)
[1] A. Mozzillo, L. Zecchini, L. Gagliardelli, A. Aslam, S. Bergamaschi, and G. Simonini, "Evaluation of dataframe libraries for data preparation on a single machine," in *Proc. 28th Int. Conf. Extending Database Technology (EDBT)*, 2025, doi: 10.48786/edbt.2025.27.
[2] M. Raasveldt and H. Mühleisen, "DuckDB: An embeddable analytical database," in *Proc. 2019 Int. Conf. Management of Data (SIGMOD)*, 2019, pp. 1981–1984, doi: 10.1145/3299869.3320212.
[3] J. V. Markovicz, J. S. Da Silva, R. R. B. Da Silva, G. V. S. Venier, P. Oliveira, and P. Matos, "DuckDB - Performance evaluation using Parquet, CSV, and JSON files," in *Computer and Automation Engineering (Frontiers in Artificial Intelligence and Applications)*, IOS Press, 2026, pp. 337–348, doi: 10.3233/FAIA260882.
[4] D. Petersohn, D. Tang, R. Durrani, A. Melik-Adamyan, J. E. Gonzalez, A. D. Joseph, and A. G. Parameswaran, "Flexible rule-based decomposition and metadata independence in Modin: A parallel dataframe system," *Proc. VLDB Endow.*, vol. 15, no. 3, pp. 739–751, 2021, doi: 10.14778/3494124.3494152.
[5] D. Petersohn et al., "Towards scalable dataframe systems," *Proc. VLDB Endow.*, vol. 13, no. 12, pp. 2033–2046, 2020, doi: 10.14778/3407790.3407807.
[6] M. Rocklin, "Dask: Parallel computation with blocked algorithms and task scheduling," in *Proc. 14th Python in Science Conf. (SciPy)*, 2015, pp. 126–132.
[7] W. McKinney, "Data structures for statistical computing in Python," in *Proc. 9th Python in Science Conf. (SciPy)*, 2010, pp. 56–61.
[8] K. P. Gaffney, M. Prammer, L. Brasfield, D. R. Hipp, D. Kennedy, and J. M. Patel, "SQLite: Past, present, and future," *Proc. VLDB Endow.*, vol. 15, no. 12, pp. 3535–3547, 2022, doi: 10.14778/3554821.3554842.
