"""Make the graphs and summary tables from results/runs_scaling.csv and results/runs_memory.csv."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

TOOLS = {"pandas": "#257de0", "polars": "#f47230", "duckdb": "#00b894"}
NAMES = {"pandas": "pandas", "polars": "Polars", "duckdb": "DuckDB"}
JOBS = {"hourly": "Job 1: hourly PM2.5", "baddays": "Job 2: bad-air days"}
FORMATS = {"csv": "CSV", "parquet": "Parquet"}
SIZES = {"1m": "1 million", "5m": "5 million", "full": "18.9 million"}
LIMITS = ["4G", "2G", "1G", "512M", "256M"]
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 10, "text.color": INK})


def style(ax):
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)


def scaling_chart(med, col, title, fmt, path):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5), sharex=True)
    for r, job in enumerate(JOBS):
        for c, ext in enumerate(FORMATS):
            ax = axes[r][c]
            for i, tool in enumerate(TOOLS):
                vals = [med.loc[(job, tool, s, ext), col] for s in SIZES]
                bars = ax.bar([x + (i - 1) * 0.28 for x in range(3)], vals, 0.25,
                              color=TOOLS[tool], label=NAMES[tool])
                ax.bar_label(bars, [fmt.format(v) for v in vals], fontsize=8, padding=2)
            ax.set_title(f"{JOBS[job]}, {FORMATS[ext]} file", loc="left", fontsize=11)
            ax.set_xticks(range(3), SIZES.values())
            ax.margins(y=0.14)
            style(ax)
            if r == 1:
                ax.set_xlabel("Number of rows", color=MUTED)
    h, l = axes[0][0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", ncol=3, frameon=False)
    fig.suptitle(f"{title} (median of 5 runs, lower is better)", x=0.01, ha="left", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    fig.savefig(path, dpi=160)
    plt.close(fig)


def memory_chart(summary, path):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6))
    for r, job in enumerate(JOBS):
        for c, ext in enumerate(FORMATS):
            ax = axes[r][c]
            ax.set_xlim(-0.5, len(LIMITS) - 0.5)
            ax.set_ylim(len(TOOLS) - 0.5, -0.5)
            for y, tool in enumerate(TOOLS):
                for x, lim in enumerate(LIMITS):
                    row = summary.loc[(job, tool, ext, lim)]
                    ok = row["finished"] == row["runs"]
                    ax.add_patch(plt.Rectangle((x - 0.47, y - 0.42), 0.94, 0.84,
                                               color="#ffffff" if ok else "#efefef",
                                               ec=GRID if ok else "#efefef"))
                    if ok:
                        text, color = f"{row['seconds']:.1f} s", INK
                    elif row["finished"] == 0:
                        text, color = "✗ out of\nmemory", MUTED
                    else:
                        text, color = f"{int(row['finished'])}/{int(row['runs'])} runs\nfinished", MUTED
                    ax.text(x, y, text, ha="center", va="center", fontsize=8.5, color=color)
            ax.set_xticks(range(len(LIMITS)), [l.replace("G", " GB").replace("M", " MB") for l in LIMITS])
            ax.set_yticks(range(len(TOOLS)), [NAMES[t] for t in TOOLS])
            ax.tick_params(colors=MUTED, length=0)
            ax.spines[:].set_visible(False)
            ax.set_title(f"{JOBS[job]}, {FORMATS[ext]} file", loc="left", fontsize=11)
            if r == 1:
                ax.set_xlabel("Memory allowed", color=MUTED)
    fig.suptitle("Full data (18.9 million rows) with less and less memory: time taken, or ✗ if stopped",
                 x=0.01, ha="left", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(path, dpi=160)
    plt.close(fig)


scaling = pd.read_csv("results/runs_scaling.csv")
med = scaling.groupby(["job", "tool", "size", "format"])[["seconds", "peak_mb"]].median()
med.round(3).reset_index().to_csv("results/summary_scaling.csv", index=False)
scaling_chart(med, "seconds", "Time taken in seconds", "{:.2f}", "results/graph_time.png")
scaling_chart(med, "peak_mb", "Peak memory in MB", "{:.0f}", "results/graph_memory.png")

mem = pd.read_csv("results/runs_memory.csv")
mem["ok"] = mem["status"] == "ok"
summary = mem.groupby(["job", "tool", "format", "memory_limit"]).agg(
    runs=("ok", "size"), finished=("ok", "sum"), seconds=("seconds", "median"), peak_mb=("peak_mb", "median"))
summary.round(3).reset_index().to_csv("results/summary_memory.csv", index=False)
memory_chart(summary, "results/graph_memory_limits.png")
print("made results/graph_time.png, graph_memory.png, graph_memory_limits.png")
