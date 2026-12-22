"""Two jobs, each written three times: pandas, Polars and DuckDB.

Job "hourly":   remove missing PM2.5 readings -> change time to Indian time ->
                for every state, city and hour: number of readings, average and highest PM2.5
Job "baddays":  average PM2.5 for every station and day -> for every city: how many
                station-days were above India's daily limit of 60 µg/m³ (CPCB NAAQS)

Both jobs save their answer as a CSV file.
"""
PM = "PM2.5 (µg/m³)"
COLS = ["Station ID", "State", "City", "Timestamp", PM]
LIMIT = 60          # India's 24-hour PM2.5 standard, µg/m³
# Some daily averages are exactly 60. Tools add numbers in a different order, so
# one may get 60.0000000000001 and another 59.9999999999999. "Above the limit"
# therefore means above 60 + EPS, so all tools agree.
EPS = 1e-9
IST = 330           # Indian time is UTC + 330 minutes
# Times in the files are UTC. Parquet marks them as UTC, CSV does not. Every tool
# first turns them into plain UTC times, then adds 330 minutes. (DuckDB would
# otherwise apply the computer's own time zone on top, shifting hours twice.)
# Fair rule for reading CSV dates: each tool uses its own fastest normal way
# (tested on the taxi data: Polars is much faster when told the format,
# pandas is faster when it detects the format itself, DuckDB showed no difference).
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
# CSV has no column types. Polars guesses them from the first rows, and the full
# file starts with empty PM2.5 values, so Polars guessed "text" and failed.
# All three tools are therefore told that PM2.5 is a decimal number.


# ---------------- pandas ----------------
def _pandas_read(src):
    import pandas as pd
    if src.endswith(".csv"):
        df = pd.read_csv(src, usecols=COLS, parse_dates=["Timestamp"], dtype={PM: "float64"})
    else:
        df = pd.read_parquet(src, columns=COLS)
        df["Timestamp"] = df["Timestamp"].dt.tz_localize(None)
    df = df.dropna(subset=[PM])
    df["Timestamp"] = df["Timestamp"] + pd.Timedelta(minutes=IST)
    return df


def pandas_hourly(src, out):
    df = _pandas_read(src)
    df["hour"] = df["Timestamp"].dt.hour
    res = (df.groupby(["State", "City", "hour"], as_index=False)[PM]
             .agg(readings="size", avg_pm25="mean", max_pm25="max")
             .sort_values(["State", "City", "hour"]))
    res.to_csv(out, index=False)


def pandas_baddays(src, out):
    df = _pandas_read(src)
    df["day"] = df["Timestamp"].dt.date
    daily = df.groupby(["State", "City", "Station ID", "day"], as_index=False)[PM].mean()
    daily["bad"] = daily[PM] > LIMIT + EPS
    res = (daily.groupby(["State", "City"], as_index=False)
                .agg(station_days=("bad", "size"), bad_days=("bad", "sum"))
                .sort_values(["State", "City"]))
    res.to_csv(out, index=False)


# ---------------- Polars ----------------
def _polars_read(src):
    import polars as pl
    if src.endswith(".csv"):
        lf = pl.scan_csv(src, schema_overrides={PM: pl.Float64}).with_columns(pl.col("Timestamp").str.to_datetime(DATE_FORMAT))
    else:
        lf = pl.scan_parquet(src).with_columns(pl.col("Timestamp").dt.replace_time_zone(None))
    return (lf.select(COLS).drop_nulls(PM)
              .with_columns(pl.col("Timestamp").dt.offset_by(f"{IST}m")))


def polars_hourly(src, out):
    import polars as pl
    res = (_polars_read(src)
           .group_by("State", "City", hour=pl.col("Timestamp").dt.hour())
           .agg(readings=pl.len(), avg_pm25=pl.col(PM).mean(), max_pm25=pl.col(PM).max())
           .sort("State", "City", "hour")
           .collect())
    res.write_csv(out)


def polars_baddays(src, out):
    import polars as pl
    res = (_polars_read(src)
           .group_by("State", "City", "Station ID", day=pl.col("Timestamp").dt.date())
           .agg(pl.col(PM).mean())
           .group_by("State", "City")
           .agg(station_days=pl.len(), bad_days=(pl.col(PM) > LIMIT + EPS).sum())
           .sort("State", "City")
           .collect())
    res.write_csv(out)


# ---------------- DuckDB ----------------
def _duckdb_run(src, out, query):
    import duckdb
    table = f"read_csv('{src}', types={{'{PM}': 'DOUBLE'}})" if src.endswith(".csv") else f"'{src}'"
    readings = f"""
        SELECT "Station ID" AS station, State, City, "Timestamp"::TIMESTAMP + INTERVAL {IST} MINUTE AS ts, "{PM}" AS pm
        FROM {table} WHERE "{PM}" IS NOT NULL"""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute(f"COPY (WITH r AS ({readings}) {query}) TO '{out}' (HEADER)")


def duckdb_hourly(src, out):
    _duckdb_run(src, out, """
        SELECT State, City, hour(ts) AS hour, count(*) AS readings, avg(pm) AS avg_pm25, max(pm) AS max_pm25
        FROM r GROUP BY ALL ORDER BY State, City, hour""")


def duckdb_baddays(src, out):
    _duckdb_run(src, out, f"""
        SELECT State, City, count(*) AS station_days, count_if(pm > {LIMIT + EPS}) AS bad_days
        FROM (SELECT State, City, station, ts::DATE AS day, avg(pm) AS pm FROM r GROUP BY ALL)
        GROUP BY ALL ORDER BY State, City""")


JOBS = {
    "hourly": {"pandas": pandas_hourly, "polars": polars_hourly, "duckdb": duckdb_hourly},
    "baddays": {"pandas": pandas_baddays, "polars": polars_baddays, "duckdb": duckdb_baddays},
}
