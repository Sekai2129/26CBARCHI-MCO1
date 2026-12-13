
"""
PythonProgram_ALCARAZ-DIWA-TAGLE.py

Python implementation of tally_term_units() for the CBARCHI machine project.

This function adds the units of each course to its assigned term.
If a course is already credited, its units are not included.

The program also measures how long the function takes to process
different array sizes.
"""

import argparse
import time

NUM_TERMS = 16
RUNS = 5
ARRAY_SIZES = [1_000_000, 10_000_000, 100_000_000]

# Same random number generator and seed used in the C program.
rng_state = 88172645463325252


def next_rand():
    global rng_state

    rng_state ^= (rng_state << 13) & 0xFFFFFFFFFFFFFFFF
    rng_state ^= rng_state >> 7
    rng_state ^= (rng_state << 17) & 0xFFFFFFFFFFFFFFFF

    return rng_state & 0xFFFFFFFFFFFFFFFF


def reset_random():
    global rng_state
    rng_state = 88172645463325252


def tally_term_units_python(units, credited, term, n, term_totals):
    """
    Add the units of courses that have not been credited yet.

    Parameters:
        units: Units assigned to each course.
        credited: 1 if the course is credited, 0 otherwise.
        term: Term number assigned to each course (0-15).
        n: Number of elements in the arrays.
        term_totals: Array that stores the total units per term.

    The term_totals array must be initialized to zeros before calling.
    """
    for i in range(n):
        if credited[i] == 0:
            term_totals[term[i]] += units[i]


def generate_data(n):
    # Using bytearray makes each value take up only one byte,
    # similar to uint8_t in the C implementation.
    units = bytearray(n)
    credited = bytearray(n)
    term = bytearray(n)

    for i in range(n):
        value = next_rand()

        units[i] = (value % 5) + 1
        credited[i] = 1 if ((value >> 8) % 10) == 0 else 0
        term[i] = (value >> 16) % NUM_TERMS

    return units, credited, term


def check_results(units, credited, term, n):
    # Calculate the totals again to check if the results are correct.
    totals = [0] * NUM_TERMS

    for i in range(n):
        if credited[i] == 0:
            totals[term[i]] += units[i]

    return totals


def benchmark(n, runs):
    print(f"\nArray size: {n:,}")

    try:
        units, credited, term = generate_data(n)
    except MemoryError:
        print("Not enough memory to create the arrays.")
        return

    total_time = 0.0
    term_totals = [0] * NUM_TERMS

    # Run once before measuring the execution time.
    tally_term_units_python(
        units, credited, term, n, [0] * NUM_TERMS
    )

    for run in range(runs):
        # Reset the totals before every run.
        term_totals = [0] * NUM_TERMS

        start = time.perf_counter()
        tally_term_units_python(units, credited, term, n, term_totals)
        end = time.perf_counter()

        total_time += (end - start) * 1000

    average_time = total_time / runs

    # Check the results after benchmarking.
    expected_totals = check_results(units, credited, term, n)
    match = term_totals == expected_totals
    all_units = sum(term_totals)

    print(f"Python average time: {average_time:.3f} ms")
    print(f"Counted units: {all_units}")
    print(f"Results match: {'Yes' if match else 'No'}")

    print("Units per term:")
    for i in range(NUM_TERMS):
        print(f"Term {i}: {term_totals[i]}")

    del units, credited, term


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark the Python tally_term_units function."
    )

    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=ARRAY_SIZES,
        help="Array sizes to test."
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=RUNS,
        help="Number of times each test is repeated."
    )

    args = parser.parse_args()

    if args.runs < 1:
        parser.error("The number of runs must be at least 1.")

    if any(size < 1 for size in args.sizes):
        parser.error("Array sizes must be greater than 0.")

    print("Function: tally_term_units_python")
    print(f"Average of {args.runs} runs (milliseconds)")
    print("The same generated data is used for each test.")

    for size in args.sizes:
        # Start with the same random seed for each array size.
        reset_random()
        benchmark(size, args.runs)


if __name__ == "__main__":
    main()
