/*
 * tests/branchless_bench.c
 *
 * Supporting experiment for the analysis: how much of the gap between
 * the readable C loop and the assembly loop is caused by the
 * data-dependent branch, and how much by the language itself?
 *
 * Four implementations of the same computation are compared at 100M:
 *
 *   C  branchy        - the submitted C code (gcc -O2 chooses a branch)
 *   ASM branchy       - tally_term_units_branch
 *   C  branchless     - units[i] * (credited[i] ^ 1)
 *   ASM branchless    - tally_term_units (mask with AND)
 *
 * Build:  make branchless
 */

#define _POSIX_C_SOURCE 200809L

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

#define NUM_TERMS 16
#define SEED      88172645463325252ULL

extern void tally_term_units(const uint8_t *, const uint8_t *,
                             const uint8_t *, long long, long long *);
extern void tally_term_units_branch(const uint8_t *, const uint8_t *,
                                    const uint8_t *, long long, long long *);

void tally_term_units_c(const uint8_t *, const uint8_t *,
                        const uint8_t *, long long, long long *);

__attribute__((noinline))
static void tally_c_branchless(const uint8_t *units, const uint8_t *credited,
                               const uint8_t *term, long long n,
                               long long *termTotals)
{
    for (long long i = 0; i < n; i++) {
        /* credited is 0 or 1, so (credited ^ 1) is a 0/1 multiplier. */
        termTotals[term[i]] += (long long)units[i] *
                               (long long)(credited[i] ^ 1);
    }
}

static double now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec / 1.0e6;
}

static uint64_t state;

static uint64_t rnd(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

typedef void (*fn_t)(const uint8_t *, const uint8_t *,
                     const uint8_t *, long long, long long *);

int main(int argc, char **argv)
{
    long long n = (argc > 1) ? atoll(argv[1]) : 100000000LL;
    int runs = (argc > 2) ? atoi(argv[2]) : 7;

    uint8_t *units = malloc((size_t)n);
    uint8_t *credited = malloc((size_t)n);
    uint8_t *term = malloc((size_t)n);
    if (!units || !credited || !term) {
        fprintf(stderr, "not enough memory\n");
        return 1;
    }

    state = SEED;
    for (long long i = 0; i < n; i++) {
        uint64_t r = rnd();
        units[i] = (uint8_t)((r % 5) + 1);
        credited[i] = (uint8_t)(((r >> 8) % 10) == 0);
        term[i] = (uint8_t)((r >> 16) % NUM_TERMS);
    }

    const char *names[4] = {
        "C branchy", "ASM branchy", "C branchless", "ASM branchless"
    };
    fn_t fns[4] = {
        tally_term_units_c, tally_term_units_branch,
        tally_c_branchless, tally_term_units
    };
    long long totals[4][NUM_TERMS];

    /* warm-up */
    for (int f = 0; f < 4; f++) {
        memset(totals[f], 0, sizeof(totals[f]));
        fns[f](units, credited, term, n, totals[f]);
    }

    double elapsed[4] = {0};

    for (int run = 0; run < runs; run++) {
        for (int k = 0; k < 4; k++) {
            int f = (run + k) % 4;
            memset(totals[f], 0, sizeof(totals[f]));
            double t0 = now_ms();
            fns[f](units, credited, term, n, totals[f]);
            double t1 = now_ms();
            elapsed[f] += t1 - t0;
        }
    }

    printf("Branchless experiment, n = %lld, %d runs (mean)\n\n", n, runs);
    for (int f = 0; f < 4; f++) {
        printf("%-14s %9.3f ms\n", names[f], elapsed[f] / runs);
    }

    int ok = 1;
    for (int f = 1; f < 4; f++) {
        if (memcmp(totals[0], totals[f], sizeof(totals[0])) != 0) ok = 0;
    }
    printf("\nchecksums: ");
    for (int f = 0; f < 4; f++) {
        long long s = 0;
        for (int t = 0; t < NUM_TERMS; t++) s += totals[f][t];
        printf("%lld ", s);
    }
    printf("\nall implementations agree: %s\n", ok ? "yes" : "NO");

    free(units);
    free(credited);
    free(term);
    return ok ? 0 : 1;
}
