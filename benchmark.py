"""Run every tool on every file, several times, and save time + peak memory.

Each run is a new Python process, so one run cannot help or slow the next.
Usage: python benchmark.py [repeats]
"""
import csv, importlib, itertools, json, os, platform, random, subprocess, sys, time

SIZES, FORMATS = ["100k", "1m", "full"], ["csv", "parquet"]


def one_run(tool, src, out):
    from pipelines import TOOLS
    importlib.import_module(tool)          # import time is not counted
    if tool == "pandas":
        import pyarrow.parquet             # pandas loads this for Parquet
    start = time.perf_counter()
    TOOLS[tool](src, out)
    seconds = time.perf_counter() - start
    with open("/proc/self/status") as f:   # VmHWM = highest memory used (Linux)
        peak_kb = next(int(l.split()[1]) for l in f if l.startswith("VmHWM"))
    print(json.dumps({"seconds": round(seconds, 4), "peak_mb": round(peak_kb / 1024, 1)}))


def check_same(size, fmt, tools):
    import pandas as pd
    base = pd.read_csv(f"results/out_pandas_{size}_{fmt}.csv", keep_default_na=False)
    for tool in tools:
        other = pd.read_csv(f"results/out_{tool}_{size}_{fmt}.csv", keep_default_na=False)
        pd.testing.assert_frame_equal(base, other, check_dtype=False, rtol=1e-6)
    print(f"same answer in all tools: {size} {fmt} ({len(base)} rows, {base.trips.sum():,} trips)")


def main(repeats):
    from importlib.metadata import version
    from pipelines import TOOLS
    jobs = list(itertools.product(range(1, repeats + 1), TOOLS, SIZES, FORMATS))
    random.Random(42).shuffle(jobs)        # random order, so no tool always goes first
    rows = []
    for rep, tool, size, fmt in jobs:
        src, out = f"data/trips_{size}.{fmt}", f"results/out_{tool}_{size}_{fmt}.csv"
        p = subprocess.run([sys.executable, __file__, "--one", tool, src, out],
                           capture_output=True, text=True)
        if p.returncode:
            sys.exit(f"FAILED {tool} {size} {fmt}\n{p.stderr}")
        rows.append({"tool": tool, "size": size, "format": fmt, "repeat": rep, **json.loads(p.stdout)})
    for size, fmt in itertools.product(SIZES, FORMATS):
        check_same(size, fmt, TOOLS)
    with open("results/runs.csv", "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
    info = {"cpu_cores": os.cpu_count(), "system": platform.platform(),
            "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1),
            "python": platform.python_version(), "repeats": repeats,
            **{t: version(t) for t in TOOLS}}
    json.dump(info, open("results/machine.json", "w"), indent=2)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        one_run(*sys.argv[2:])
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
