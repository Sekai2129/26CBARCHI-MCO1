#!/usr/bin/env python3
"""
Combine the three independent native benchmark runs and the Python run into
results/summary.csv, and write an averaged results/native_results.csv.

Inputs:
    results/native_run1.csv ... results/native_run3.csv
    results/python_results.csv

Outputs:
    results/native_results.csv
    results/summary.csv

Run from the project root:
    python3 tools/combine_results.py
"""

import csv
import glob
import os
import statistics

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS = os.path.join(ROOT, "results")

NUMERIC_NATIVE = [
    "c_mean_ms", "c_min_ms", "c_median_ms",
    "asm_mean_ms", "asm_min_ms", "asm_median_ms",
    "branch_mean_ms", "branch_min_ms", "branch_median_ms",
]


def read_csv(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    run_paths = sorted(glob.glob(os.path.join(RESULTS, "native_run*.csv")))
    if len(run_paths) < 2:
        raise SystemExit("need at least two results/native_run*.csv files")

    runs = [read_csv(p) for p in run_paths]
    sizes = sorted(int(r["n"]) for r in runs[0])
    for run in runs:
        if sorted(int(r["n"]) for r in run) != sizes:
            raise SystemExit("native runs do not contain the same array sizes")

    # index each run by n
    indexed = [{int(r["n"]): r for r in run} for run in runs]

    native_rows = []
    for n in sizes:
        rows = [run[n] for run in indexed]
        out = {"n": n}
        for field in NUMERIC_NATIVE:
            out[field] = statistics.mean(float(r[field]) for r in rows)
        checksums = {int(r["checksum"]) for r in rows}
        if len(checksums) != 1:
            raise SystemExit("checksums differ between native runs at n=%d" % n)
        out["checksum"] = checksums.pop()
        out["match"] = int(all(r["match"] == "1" for r in rows))
        native_rows.append(out)

    with open(os.path.join(RESULTS, "native_results.csv"), "w", newline="") as f:
        fields = ["n"] + NUMERIC_NATIVE + ["checksum", "match"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in native_rows:
            writer.writerow({k: (f"{row[k]:.6f}" if isinstance(row[k], float)
                                 else row[k]) for k in fields})

    python_path = os.path.join(RESULTS, "python_results.csv")
    python_rows = {int(r["n"]): r for r in read_csv(python_path)}

    summary = []
    for row in native_rows:
        n = row["n"]
        if n not in python_rows:
            raise SystemExit("missing Python result for n=%d" % n)
        p = float(python_rows[n]["python_mean_ms"])
        c = row["c_mean_ms"]
        a = row["asm_mean_ms"]
        b = row["branch_mean_ms"]
        summary.append({
            "n": n,
            "c_ms": c,
            "asm_ms": a,
            "branch_ms": b,
            "python_ms": p,
            "c_over_asm": c / a,
            "python_over_asm": p / a,
            "python_over_c": p / c,
            "asm_ns_per_elem": a * 1.0e6 / n,
            "c_ns_per_elem": c * 1.0e6 / n,
            "py_ns_per_elem": p * 1.0e6 / n,
            "asm_Melem_s": n / (a * 1.0e3),
            "c_Melem_s": n / (c * 1.0e3),
            "py_Melem_s": n / (p * 1.0e3),
            "checksum": row["checksum"],
            "match": bool(row["match"]),
        })

    with open(os.path.join(RESULTS, "summary.csv"), "w", newline="") as f:
        fields = list(summary[0].keys())
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary)

    print(f"{'n':>12} | {'C (ms)':>9} | {'ASM (ms)':>9} | "
          f"{'Python (ms)':>11} | {'C/ASM':>6} | {'Py/ASM':>7}")
    print("-" * 70)
    for r in summary:
        print(f"{r['n']:12,} | {r['c_ms']:9.3f} | {r['asm_ms']:9.3f} | "
              f"{r['python_ms']:11.3f} | {r['c_over_asm']:6.2f} | "
              f"{r['python_over_asm']:7.1f}")
    print("\nwrote results/native_results.csv and results/summary.csv")


if __name__ == "__main__":
    main()
