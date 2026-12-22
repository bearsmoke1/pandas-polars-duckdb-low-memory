"""Turn results/runs.csv into a graph and a summary table (median of all repeats)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

COLORS = {"pandas": "#257de0", "polars": "#f47230", "duckdb": "#00b894"}
NAMES = {"pandas": "pandas", "polars": "Polars", "duckdb": "DuckDB"}
SIZES = {"100k": "100,000", "1m": "1 million", "full": "3.48 million"}

runs = pd.read_csv("results/runs.csv")
med = runs.groupby(["size", "format", "tool"])[["seconds", "peak_mb"]].median()
med.reset_index().to_csv("results/summary.csv", index=False)

plt.rcParams.update({"font.size": 10, "text.color": "#191919"})
fig, axes = plt.subplots(2, 2, figsize=(10, 7), sharey="row")
for r, (col, title, fmt) in enumerate([("seconds", "Time (seconds)", "{:.2f}"),
                                       ("peak_mb", "Peak memory (MB)", "{:.0f}")]):
    for c, (ext, label) in enumerate([("csv", "CSV file"), ("parquet", "Parquet file")]):
        ax = axes[r][c]
        for i, tool in enumerate(COLORS):
            vals = [med.loc[(s, ext, tool), col] for s in SIZES]
            bars = ax.bar([x + (i - 1) * 0.28 for x in range(3)], vals, 0.25,
                          color=COLORS[tool], label=NAMES[tool])
            ax.bar_label(bars, [fmt.format(v) for v in vals], fontsize=8, padding=2)
        ax.set_title(f"{title}, {label}", loc="left", fontsize=11)
        ax.set_xticks(range(3), SIZES.values())
        ax.tick_params(colors="#666666", length=0)
        ax.grid(axis="y", color="#e7e7e7", linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.margins(y=0.12)
        if r == 1:
            ax.set_xlabel("Number of taxi trips", color="#666666")
handles, labels = axes[0][0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper right", ncol=3, frameon=False)
fig.suptitle("Same job in three tools (lower is better)", x=0.01, ha="left", fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.98))
fig.savefig("results/graph.png", dpi=160)
