/*
 * CProgram_ALCARAZ-DIWA-TAGLE.c
 *
 * CBARCHI machine project: C reference implementation + benchmark harness.
 *
 * Function under test (from the Course Flowchart Annotator):
 *
 *     tally_term_units(units, credited, term, n, termTotals)
 *
 * For every course i in [0, n):
 *     if credited[i] == 0:  termTotals[term[i]] += units[i]
 *
 * The same function is implemented three ways:
 *     1. x86-64 assembly  (AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm)
 *     2. C                (tally_term_units_c, below)
 *     3. Python           (PythonProgram_ALCARAZ-DIWA-TAGLE.py)
 *
 * Build (Linux):
 *     nasm -f elf64 -O2 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.o
 *     gcc -O2 -o benchmark CProgram_ALCARAZ-DIWA-TAGLE.c tally.o
 *
 * Build (Windows / MinGW-w64):
 *     nasm -f win64 -DWIN64 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.obj
 *     gcc -O2 -o benchmark.exe CProgram_ALCARAZ-DIWA-TAGLE.c tally.obj
 */

#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <time.h>
#endif

#define NUM_TERMS    16          /* term numbers are 0..15                  */
#define DEFAULT_RUNS 5           /* measured repetitions per array size     */
#define SEED         88172645463325252ULL


/* ---------- Implemented in AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm ---------- */

extern void tally_term_units(const uint8_t *units,
                             const uint8_t *credited,
                             const uint8_t *term,
                             long long n,
                             long long *termTotals);

/* Branchy variant, used only for the branch-prediction experiment. */
extern void tally_term_units_branch(const uint8_t *units,
                                    const uint8_t *credited,
                                    const uint8_t *term,
                                    long long n,
                                    long long *termTotals);


/* ---------- C implementation of the function ---------- */

#ifndef _WIN32
#define NOINLINE __attribute__((noinline))
#else
#define NOINLINE __declspec(noinline)
#endif

/*
 * tally_term_units_c - reference implementation.
 *
 * Parameters:
 *   units[i]      units the i-th course is worth (1..5 in this experiment)
 *   credited[i]   1 if the course is already credited, 0 otherwise
 *   term[i]       term bucket of the i-th course (0..NUM_TERMS-1)
 *   n             number of courses
 *   termTotals    output array, must be zeroed and have NUM_TERMS entries
 *
 * The function is marked noinline so that the measured call is a real
 * function call, exactly like the call into the assembly object file.
 */
NOINLINE void tally_term_units_c(const uint8_t *units,
                                 const uint8_t *credited,
                                 const uint8_t *term,
                                 long long n,
                                 long long *termTotals)
{
    for (long long i = 0; i < n; i++) {
        if (!credited[i]) {
            termTotals[term[i]] += units[i];
        }
    }
}


/* ---------- Timing ---------- */

#ifndef TALLY_NO_MAIN   /* tests reuse only the C function above */

static double now_ms(void)
{
#ifdef _WIN32
    static LARGE_INTEGER freq;
    static int initialized = 0;
    LARGE_INTEGER counter;

    if (!initialized) {
        QueryPerformanceFrequency(&freq);
        initialized = 1;
    }
    QueryPerformanceCounter(&counter);
    return (double)counter.QuadPart * 1000.0 / (double)freq.QuadPart;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec / 1.0e6;
#endif
}


/* ---------- Reproducible random data (xorshift64, same in all languages) ---------- */

static uint64_t rng_state;

static uint64_t next_rand(void)
{
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}

static void fill_arrays(uint8_t *units, uint8_t *credited,
                        uint8_t *term, long long n)
{
    rng_state = SEED;                    /* identical data for every size */

    for (long long i = 0; i < n; i++) {
        uint64_t r = next_rand();
        units[i]    = (uint8_t)((r % 5) + 1);          /* 1..5 units       */
        credited[i] = (uint8_t)(((r >> 8) % 10) == 0); /* ~10% credited    */
        term[i]     = (uint8_t)((r >> 16) % NUM_TERMS);
    }
}


/* ---------- Small statistics helpers ---------- */

static int cmp_double(const void *a, const void *b)
{
    double x = *(const double *)a;
    double y = *(const double *)b;
    return (x > y) - (x < y);
}

static double mean_of(const double *v, int n)
{
    double sum = 0.0;
    for (int i = 0; i < n; i++) sum += v[i];
    return sum / n;
}

static double min_of(const double *v, int n)
{
    double m = v[0];
    for (int i = 1; i < n; i++) if (v[i] < m) m = v[i];
    return m;
}

static double median_of(const double *v, int n)
{
    double copy[64];                     /* RUNS is small                */
    if (n > 64) n = 64;
    memcpy(copy, v, (size_t)n * sizeof(double));
    qsort(copy, (size_t)n, sizeof(double), cmp_double);
    if (n & 1) return copy[n / 2];
    return 0.5 * (copy[n / 2 - 1] + copy[n / 2]);
}


/* ---------- Benchmark one array size ---------- */

typedef void (*tally_fn)(const uint8_t *, const uint8_t *,
                         const uint8_t *, long long, long long *);

static double time_call(tally_fn fn,
                        const uint8_t *units, const uint8_t *credited,
                        const uint8_t *term, long long n,
                        long long *totals)
{
    double t0 = now_ms();
    fn(units, credited, term, n, totals);
    double t1 = now_ms();
    return t1 - t0;
}

static void bench_tally(long long n, int runs, FILE *csv)
{
    uint8_t *units    = (uint8_t *)malloc((size_t)n);
    uint8_t *credited = (uint8_t *)malloc((size_t)n);
    uint8_t *term     = (uint8_t *)malloc((size_t)n);

    if (!units || !credited || !term) {
        printf("%12lld | not enough memory\n", n);
        free(units); free(credited); free(term);
        return;
    }

    fill_arrays(units, credited, term, n);

    long long c_totals[NUM_TERMS];
    long long asm_totals[NUM_TERMS];
    long long br_totals[NUM_TERMS];

    double c_times[64], asm_times[64], br_times[64];

    tally_fn fns[3]    = { tally_term_units_c,
                           tally_term_units,
                           tally_term_units_branch };
    long long *dsts[3] = { c_totals, asm_totals, br_totals };

    /* Warm-up: page in the arrays, prime the caches and the branch
       predictors.  Not measured. */
    memset(c_totals, 0, sizeof(c_totals));
    memset(asm_totals, 0, sizeof(asm_totals));
    memset(br_totals, 0, sizeof(br_totals));
    tally_term_units_c(units, credited, term, n, c_totals);
    tally_term_units(units, credited, term, n, asm_totals);
    tally_term_units_branch(units, credited, term, n, br_totals);

    int match = 1;

    for (int run = 0; run < runs; run++) {
        memset(c_totals, 0, sizeof(c_totals));
        memset(asm_totals, 0, sizeof(asm_totals));
        memset(br_totals, 0, sizeof(br_totals));

        /* Rotate the order so that no implementation always runs with a
           warm cache (relevant for the 1M-element case). */
        for (int k = 0; k < 3; k++) {
            int idx = (run + k) % 3;
            double dt = time_call(fns[idx], units, credited, term, n,
                                  dsts[idx]);
            if (idx == 0)      c_times[run]   = dt;
            else if (idx == 1) asm_times[run] = dt;
            else               br_times[run]  = dt;
        }

        if (memcmp(c_totals, asm_totals, sizeof(c_totals)) != 0) match = 0;
        if (memcmp(c_totals, br_totals,  sizeof(c_totals)) != 0) match = 0;
    }

    double c_mean   = mean_of(c_times, runs);
    double asm_mean = mean_of(asm_times, runs);
    double br_mean  = mean_of(br_times, runs);
    double c_min    = min_of(c_times, runs);
    double asm_min  = min_of(asm_times, runs);
    double br_min   = min_of(br_times, runs);
    double c_med    = median_of(c_times, runs);
    double asm_med  = median_of(asm_times, runs);
    double br_med   = median_of(br_times, runs);

    long long checksum = 0;
    for (int t = 0; t < NUM_TERMS; t++) checksum += asm_totals[t];

    printf("%12lld | %9.3f | %9.3f | %9.3f | %7.2f | %7.2f | %s\n",
           n, c_mean, asm_mean, br_mean, c_mean / asm_mean,
           c_mean / br_mean, match ? "match" : "MISMATCH");

    if (csv) {
        fprintf(csv,
                "%lld,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%lld,%d\n",
                n,
                c_mean, c_min, c_med,
                asm_mean, asm_min, asm_med,
                br_mean, br_min, br_med,
                checksum, match);
    }

    free(units);
    free(credited);
    free(term);
}


/* ---------- Command line ---------- */

static void usage(const char *prog)
{
    printf("Usage: %s [--runs N] [--csv PATH] [size ...]\n", prog);
    printf("  --runs N    measured repetitions per size (default %d)\n",
           DEFAULT_RUNS);
    printf("  --csv PATH  write machine-readable results to PATH\n");
    printf("  size        array length, default 1000000 10000000 100000000\n");
}

int main(int argc, char **argv)
{
    const long long defaults[] = { 1000000LL, 10000000LL, 100000000LL };
    long long sizes[32];
    int count = 0;
    int runs = DEFAULT_RUNS;
    const char *csv_path = NULL;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--runs") == 0 && i + 1 < argc) {
            runs = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--csv") == 0 && i + 1 < argc) {
            csv_path = argv[++i];
        } else if (strcmp(argv[i], "--help") == 0) {
            usage(argv[0]);
            return 0;
        } else {
            long long v = atoll(argv[i]);
            if (v <= 0) {
                fprintf(stderr, "Invalid array size: %s\n", argv[i]);
                return 1;
            }
            if (count < 32) sizes[count++] = v;
        }
    }

    if (count == 0) {
        count = (int)(sizeof(defaults) / sizeof(defaults[0]));
        memcpy(sizes, defaults, sizeof(defaults));
    }
    if (runs < 1 || runs > 64) {
        fprintf(stderr, "Number of runs must be between 1 and 64.\n");
        return 1;
    }

    FILE *csv = NULL;
    if (csv_path) {
        csv = fopen(csv_path, "w");
        if (!csv) {
            fprintf(stderr, "Could not open %s for writing.\n", csv_path);
            return 1;
        }
        fprintf(csv, "n,c_mean_ms,c_min_ms,c_median_ms,"
                     "asm_mean_ms,asm_min_ms,asm_median_ms,"
                     "branch_mean_ms,branch_min_ms,branch_median_ms,"
                     "checksum,match\n");
    }

    printf("tally_term_units benchmark - %d measured runs per size\n", runs);
    printf("Times are in milliseconds (mean of runs, lower is better).\n\n");
    printf("%12s | %9s | %9s | %9s | %7s | %7s | result\n",
           "array size", "C (ms)", "ASM (ms)", "ASM-br (ms)",
           "C/ASM", "C/ASM-br");
    printf("-------------+-----------+-----------+-----------+---------+---------+-------\n");

    for (int i = 0; i < count; i++) {
        bench_tally(sizes[i], runs, csv);
    }

    printf("\nC/ASM > 1 means the assembly function was faster than C.\n");
    printf("Checksum = sum of all 16 term totals; it must be identical in\n");
    printf("the C, assembly and Python programs for the same array size.\n");

    if (csv) fclose(csv);
    return 0;
}

#endif /* TALLY_NO_MAIN */
