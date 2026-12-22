"""Run the jobs and record time, peak memory and whether each run finished.

Two experiments:
  scaling  - no memory limit, 3 data sizes, 5 repeats
  memory   - full data (18.9 million rows), memory limited to 4 GB ... 256 MB, 3 repeats

Each run is a new Python process, started in random order. A memory limit is set
with Linux control groups (systemd-run, MemoryMax, swap off): if the program needs
more, Linux stops it, which we record as "out of memory".

Usage: python benchmark.py scaling [repeats]
       python benchmark.py memory [repeats]
"""
import csv, itertools, json, os, platform, random, subprocess, sys, time

EXPERIMENTS = {
    "scaling": {"sizes": ["1m", "5m", "full"], "limits": ["none"], "repeats": 5},
    "memory": {"sizes": ["full"], "limits": ["4G", "2G", "1G", "512M", "256M"], "repeats": 3},
}
FORMATS = ["csv", "parquet"]
TIMEOUT = 600  # seconds


def one_run(job, tool, src, out):
    """Runs inside the measured process."""
    import importlib
    from pipelines import JOBS
    importlib.import_module(tool)                  # import time is not counted
    if tool == "pandas":
        importlib.import_module("pyarrow.parquet")
    start = time.perf_counter()
    JOBS[job][tool](src, out)
    seconds = time.perf_counter() - start
    with open("/proc/self/status") as f:           # VmHWM = highest memory used
        peak_kb = next(int(line.split()[1]) for line in f if line.startswith("VmHWM"))
    print(json.dumps({"seconds": round(seconds, 4), "peak_mb": round(peak_kb / 1024, 1)}))


def launch(job, tool, src, out, limit):
    cmd = [sys.executable, __file__, "--one", job, tool, src, out]
    if limit != "none":
        cmd = ["systemd-run", "--user", "--scope", "--quiet",
               "-p", f"MemoryMax={limit}", "-p", "MemorySwapMax=0"] + cmd
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "seconds": "", "peak_mb": ""}
    if p.returncode == 0:
        return {"status": "ok", **json.loads(p.stdout.strip().splitlines()[-1])}
    if p.returncode in (137, -9) or "MemoryError" in p.stderr or "out of memory" in p.stderr.lower():
        return {"status": "out of memory", "seconds": "", "peak_mb": ""}
    sys.exit(f"FAILED {job} {tool} {src} limit={limit}\n{p.stderr[-3000:]}")


def check_same(outdir):
    """All tools must give the same answer for the same job and file."""
    import glob
    import pandas as pd
    groups = {}
    for path in glob.glob(f"{outdir}/*.csv"):
        job, tool, rest = os.path.basename(path).split("__", 2)
        groups.setdefault((job, rest), []).append(path)
    for (job, rest), paths in sorted(groups.items()):
        base = pd.read_csv(paths[0], keep_default_na=False)
        for p in paths[1:]:
            pd.testing.assert_frame_equal(base, pd.read_csv(p, keep_default_na=False),
                                          check_dtype=False, rtol=1e-6)
    print(f"checked {len(groups)} job/file pairs: all tools that finished gave the same answer")


def main(name, repeats):
    from importlib.metadata import version
    from pipelines import JOBS
    exp = EXPERIMENTS[name]
    repeats = repeats or exp["repeats"]
    outdir = f"results/out_{name}"
    os.makedirs(outdir, exist_ok=True)
    jobs = list(itertools.product(range(1, repeats + 1), JOBS, ["pandas", "polars", "duckdb"],
                                  exp["sizes"], FORMATS, exp["limits"]))
    random.Random(42).shuffle(jobs)                # random order: no tool always goes first
    rows = []
    for i, (rep, job, tool, size, fmt, limit) in enumerate(jobs, 1):
        src = f"data/aq_{size}.{fmt}"
        out = f"{outdir}/{job}__{tool}__{size}_{fmt}_{limit}.csv"
        r = launch(job, tool, src, out, limit)
        rows.append({"job": job, "tool": tool, "size": size, "format": fmt,
                     "memory_limit": limit, "repeat": rep, **r})
        print(f"[{i}/{len(jobs)}] {job} {tool} {size} {fmt} limit={limit}: {r['status']} {r['seconds']}", flush=True)
    with open(f"results/runs_{name}.csv", "w", newline="") as f:   # save first, then check
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    info = {"cpu_cores": os.cpu_count(), "system": platform.platform(),
            "ram_gb": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1),
            "python": platform.python_version(),
            **{t: version(t) for t in ["pandas", "polars", "duckdb", "pyarrow"]}}
    with open("results/machine.json", "w") as f:
        json.dump(info, f, indent=2)
    check_same(outdir)


if __name__ == "__main__":
    if sys.argv[1] == "--one":
        one_run(*sys.argv[2:])
    else:
        main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0)
