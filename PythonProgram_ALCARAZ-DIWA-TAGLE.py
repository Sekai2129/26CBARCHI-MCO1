#!/usr/bin/env python3
"""
PythonProgram_ALCARAZ-DIWA-TAGLE.py

Python implementation of tally_term_units() for the CBARCHI machine project.

The function adds the units of every course to the bucket of its term.
Courses that are already credited contribute 0 units.

The program also benchmarks the function for several array sizes and can
write the results as CSV so they can be compared with the C and assembly
measurements.

Usage:
    python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py
    python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py --sizes 1000000 10000000
    python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py --runs 3 --csv python_results.csv
"""

import argparse
import csv
import time

NUM_TERMS = 16
DEFAULT_RUNS = 5
DEFAULT_SIZES = [1_000_000, 10_000_000, 100_000_000]
SEED = 88172645463325252

MASK64 = (1 << 64) - 1


def tally_term_units_python(units, credited, term, n, term_totals):
    """
    Add the units of courses that have not been credited yet.

    Parameters:
        units:       units assigned to each course (1..5)
        credited:    1 if the course is credited, 0 otherwise
        term:        term number assigned to each course (0..15)
        n:           number of elements in the arrays
        term_totals: output list with NUM_TERMS entries, zeroed by caller

    term_totals[term[i]] += units[i] for every i where credited[i] == 0.
    """
    for unit, is_credited, term_no in zip(units, credited, term):
        if is_credited == 0:
            term_totals[term_no] += unit


def generate_data(n):
    """
    Build the same three byte arrays as the C program (same xorshift64
    generator and the same seed), so that the checksum can be compared
    across languages.
    """
    units = bytearray(n)
    credited = bytearray(n)
    term = bytearray(n)

    x = SEED
    for i in range(n):
        x ^= (x << 13) & MASK64
        x ^= x >> 7
        x ^= (x << 17) & MASK64
        x &= MASK64

        units[i] = (x % 5) + 1
        credited[i] = 1 if ((x >> 8) % 10) == 0 else 0
        term[i] = (x >> 16) % NUM_TERMS

    return units, credited, term


def benchmark(n, runs):
    try:
        units, credited, term = generate_data(n)
    except MemoryError:
        print(f"{n:,}: not enough memory to create the arrays")
        return None

    # Warm-up run (not measured): primes the interpreter's caches.
    tally_term_units_python(units, credited, term, n, [0] * NUM_TERMS)

    times = []

    for _ in range(runs):
        totals = [0] * NUM_TERMS
        start = time.perf_counter()
        tally_term_units_python(units, credited, term, n, totals)
        end = time.perf_counter()
        times.append((end - start) * 1000.0)

    mean_ms = sum(times) / len(times)
    min_ms = min(times)
    checksum = sum(totals)

    print(f"{n:12,} | {mean_ms:10.3f} | {min_ms:10.3f} | {checksum:18,}")

    del units, credited, term
    return n, mean_ms, min_ms, checksum


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark the Python tally_term_units implementation."
    )
    parser.add_argument(
        "--sizes", nargs="+", type=int, default=DEFAULT_SIZES,
        help="array sizes to test (default: 1M, 10M, 100M)"
    )
    parser.add_argument(
        "--runs", type=int, default=DEFAULT_RUNS,
        help="measured repetitions per size (default: 5)"
    )
    parser.add_argument(
        "--csv", default=None,
        help="write the results to this CSV file"
    )
    args = parser.parse_args()

    if args.runs < 1 or args.runs > 64:
        parser.error("the number of runs must be between 1 and 64")
    if any(size < 1 for size in args.sizes):
        parser.error("array sizes must be greater than 0")

    print(f"Python tally_term_units benchmark - {args.runs} runs per size")
    print("Times are in milliseconds.\n")
    print(f"{'array size':>12} | {'mean (ms)':>10} | {'min (ms)':>10} | "
          f"{'checksum':>18}")
    print("-" * 62)

    rows = []
    for size in args.sizes:
        row = benchmark(size, args.runs)
        if row is not None:
            rows.append(row)

    if args.csv:
        with open(args.csv, "w", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["n", "python_mean_ms", "python_min_ms",
                             "checksum"])
            writer.writerows(rows)
        print(f"\nCSV written to {args.csv}")


if __name__ == "__main__":
    main()
