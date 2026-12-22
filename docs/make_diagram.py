"""Draws docs/architecture.png: how the experiment works, from data to graphs."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

INK, MUTED, LINE = "#191919", "#666666", "#9c9c9c"
FILL = {"data": "#e8f1fc", "step": "#ffffff", "tool": "#fdebe1", "out": "#e3f6f0"}

fig, ax = plt.subplots(figsize=(12, 6.2))
ax.set_xlim(0, 12); ax.set_ylim(0, 6.2); ax.axis("off")


def box(x, y, w, h, title, lines, kind):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=FILL[kind], ec=LINE, lw=1))
    ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=10.5, weight="bold", color=INK)
    ax.text(x + w / 2, y + h - 0.68, "\n".join(lines), ha="center", va="top", fontsize=8.6,
            color=MUTED, linespacing=1.45)


def arrow(x1, y1, x2, y2):
    ax.annotate("", (x2, y2), (x1, y1), arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.3))


box(0.2, 3.6, 2.3, 2.2, "1. Data", ["CPCB air quality, 2025", "every 15 minutes", "~600 stations", "18.9 million rows"], "data")
box(3.0, 3.6, 2.5, 2.2, "2. prepare_data.py", ["random samples:", "1 M, 5 M, 18.9 M rows", "each saved as", "CSV and Parquet"], "step")
box(6.0, 3.6, 2.7, 2.2, "3. benchmark.py", ["random run order", "new process per run", "optional memory limit", "(Linux cgroup, no swap)"], "step")
box(9.2, 3.6, 2.6, 2.2, "4. pipelines.py", ["same 2 jobs in", "pandas | Polars | DuckDB", "Job 1: hourly PM2.5", "Job 2: bad-air days"], "tool")
box(9.2, 0.4, 2.6, 2.3, "5. Measured per run", ["time (seconds)", "peak memory (MB)", "finished or", "out of memory", "+ the answer table"], "out")
box(6.0, 0.4, 2.7, 2.3, "6. Answer check", ["all tools must give", "the same answer", "for the same job", "and file"], "step")
box(3.0, 0.4, 2.5, 2.3, "7. make_graph.py", ["medians of repeats", "3 graphs", "2 summary tables"], "step")
box(0.2, 0.4, 2.3, 2.3, "8. Results", ["speed vs data size", "memory vs data size", "memory limit where", "each tool fails"], "out")

for x1, x2 in [(2.5, 3.0), (5.5, 6.0), (8.7, 9.2)]:
    arrow(x1, 4.7, x2, 4.7)
arrow(10.5, 3.6, 10.5, 2.7)
for x1, x2 in [(9.2, 8.7), (6.0, 5.5), (3.0, 2.5)]:
    arrow(x1, 1.55, x2, 1.55)
ax.text(6, 6.05, "Experiment 1: no limit, 3 sizes, 5 repeats  |  Experiment 2: full data, 4 GB → 256 MB, 3 repeats",
        ha="center", fontsize=10, color=INK)
fig.tight_layout()
fig.savefig("docs/architecture.png", dpi=160)
