"""The same job written three times: pandas, Polars and DuckDB.

Steps: read -> filter bad trips -> add columns -> join zone names
       -> group by borough and hour -> sort -> save as CSV
"""
ZONES = "data/zones.csv"
COLS = ["tpep_pickup_datetime", "tpep_dropoff_datetime", "PULocationID",
        "trip_distance", "fare_amount", "tip_amount", "total_amount"]
# Fair rule for reading CSV dates: each tool uses its own fastest normal way.
# Reading the largest CSV: Polars about 4 s when guessing, 0.6 s with a format.
# pandas is the opposite: about 1.6 s automatic, 4.3 s with this format.
# DuckDB showed no clear difference, so it stays automatic.
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def run_pandas(src, out):
    import pandas as pd
    if src.endswith(".csv"):
        df = pd.read_csv(src, usecols=COLS, parse_dates=COLS[:2])
    else:
        df = pd.read_parquet(src, columns=COLS)
    # keep_default_na=False: the zone file has the text "N/A", which pandas
    # would otherwise treat as missing and silently drop in the group step.
    zones = pd.read_csv(ZONES, usecols=["LocationID", "Borough"], keep_default_na=False)

    df["minutes"] = (df["tpep_dropoff_datetime"] - df["tpep_pickup_datetime"]).dt.total_seconds() / 60
    df = df[(df["trip_distance"] > 0) & (df["fare_amount"] > 0) & df["minutes"].between(1, 180)]
    df = df.assign(hour=df["tpep_pickup_datetime"].dt.hour,
                   tip_pct=df["tip_amount"] / df["fare_amount"] * 100)
    df = df.merge(zones, left_on="PULocationID", right_on="LocationID")
    res = (df.groupby(["Borough", "hour"], as_index=False)
             .agg(trips=("fare_amount", "size"), avg_fare=("fare_amount", "mean"),
                  avg_minutes=("minutes", "mean"), avg_tip_pct=("tip_pct", "mean"),
                  revenue=("total_amount", "sum"))
             .sort_values(["Borough", "hour"]))
    res.to_csv(out, index=False)


def run_polars(src, out):
    import polars as pl
    if src.endswith(".csv"):
        lf = pl.scan_csv(src).with_columns(pl.col(COLS[:2]).str.to_datetime(DATE_FORMAT))
    else:
        lf = pl.scan_parquet(src)
    zones = pl.scan_csv(ZONES).select(pl.col("LocationID").cast(pl.Int64), "Borough")

    res = (lf.select(COLS)
             .with_columns(pl.col("PULocationID").cast(pl.Int64),
                           minutes=(pl.col("tpep_dropoff_datetime") - pl.col("tpep_pickup_datetime"))
                           .dt.total_microseconds() / 60e6)
             .filter((pl.col("trip_distance") > 0) & (pl.col("fare_amount") > 0)
                     & pl.col("minutes").is_between(1, 180))
             .with_columns(hour=pl.col("tpep_pickup_datetime").dt.hour(),
                           tip_pct=pl.col("tip_amount") / pl.col("fare_amount") * 100)
             .join(zones, left_on="PULocationID", right_on="LocationID")
             .group_by("Borough", "hour")
             .agg(trips=pl.len(), avg_fare=pl.col("fare_amount").mean(),
                  avg_minutes=pl.col("minutes").mean(), avg_tip_pct=pl.col("tip_pct").mean(),
                  revenue=pl.col("total_amount").sum())
             .sort("Borough", "hour")
             .collect())
    res.write_csv(out)


def run_duckdb(src, out):
    import duckdb
    duckdb.connect().execute(f"""
        COPY (
            WITH t AS (
                SELECT *, epoch_us(tpep_dropoff_datetime - tpep_pickup_datetime) / 60e6 AS minutes
                FROM '{src}'
            )
            SELECT z.Borough, hour(t.tpep_pickup_datetime) AS hour,
                   count(*) AS trips, avg(fare_amount) AS avg_fare,
                   avg(minutes) AS avg_minutes,
                   avg(tip_amount / fare_amount * 100) AS avg_tip_pct,
                   sum(total_amount) AS revenue
            FROM t JOIN '{ZONES}' z ON t.PULocationID = z.LocationID
            WHERE trip_distance > 0 AND fare_amount > 0 AND minutes BETWEEN 1 AND 180
            GROUP BY ALL ORDER BY ALL
        ) TO '{out}' (HEADER)
    """)


TOOLS = {"pandas": run_pandas, "polars": run_polars, "duckdb": run_duckdb}
