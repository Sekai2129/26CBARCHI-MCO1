/*
 * tests/test_correctness.c
 *
 * Cross-checks the three native implementations on edge cases and random
 * data, so that the benchmark numbers are known to be produced by correct
 * code.
 *
 * Build and run (Linux):
 *     nasm -f elf64 -O2 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.o
 *     gcc -O2 -Wall -Wextra -std=c11 -I. \
 *         tests/test_correctness.c CProgram_ALCARAZ-DIWA-TAGLE.c tally.o \
 *         -o test_correctness
 *     ./test_correctness
 *
 * or simply:  make test
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#define NUM_TERMS 16

extern void tally_term_units(const uint8_t *, const uint8_t *,
                             const uint8_t *, long long, long long *);
extern void tally_term_units_branch(const uint8_t *, const uint8_t *,
                                    const uint8_t *, long long, long long *);
void tally_term_units_c(const uint8_t *, const uint8_t *,
                        const uint8_t *, long long, long long *);

static uint64_t state = 123456789ULL;

static uint64_t rnd(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

static int failures = 0;

static void check(const char *name, long long n, int mode)
{
    size_t cap = (size_t)(n > 0 ? n : 1);
    uint8_t *units = malloc(cap);
    uint8_t *credited = malloc(cap);
    uint8_t *term = malloc(cap);

    if (!units || !credited || !term) {
        printf("FAIL %-28s out of memory\n", name);
        failures++;
        free(units); free(credited); free(term);
        return;
    }

    for (long long i = 0; i < n; i++) {
        uint64_t r = rnd();
        switch (mode) {
        case 0:                                  /* ordinary mixed data   */
            units[i] = (uint8_t)((r % 5) + 1);
            credited[i] = (uint8_t)(((r >> 8) % 10) == 0);
            term[i] = (uint8_t)((r >> 16) % NUM_TERMS);
            break;
        case 1:                                  /* everything credited   */
            units[i] = 5;
            credited[i] = 1;
            term[i] = (uint8_t)(i % NUM_TERMS);
            break;
        case 2:                                  /* nothing credited      */
            units[i] = 1;
            credited[i] = 0;
            term[i] = (uint8_t)(i % NUM_TERMS);
            break;
        case 3:                                  /* maximum term bucket   */
            units[i] = 5;
            credited[i] = (uint8_t)(i & 1);
            term[i] = NUM_TERMS - 1;
            break;
        default:                                 /* first and last term   */
            units[i] = (uint8_t)((i % 5) + 1);
            credited[i] = (uint8_t)((i % 7) == 0);
            term[i] = (uint8_t)((i & 1) ? NUM_TERMS - 1 : 0);
            break;
        }
    }

    long long c_tot[NUM_TERMS] = {0};
    long long a_tot[NUM_TERMS] = {0};
    long long b_tot[NUM_TERMS] = {0};

    tally_term_units_c(units, credited, term, n, c_tot);
    tally_term_units(units, credited, term, n, a_tot);
    tally_term_units_branch(units, credited, term, n, b_tot);

    int ok = memcmp(c_tot, a_tot, sizeof(c_tot)) == 0 &&
             memcmp(c_tot, b_tot, sizeof(c_tot)) == 0;

    long long sum = 0;
    for (int t = 0; t < NUM_TERMS; t++) sum += c_tot[t];

    /* For mode 1 (all credited) every bucket must stay zero. */
    if (mode == 1) {
        for (int t = 0; t < NUM_TERMS; t++) {
            if (c_tot[t] != 0) ok = 0;
        }
    }

    printf("%s %-28s n=%-8lld mode=%d checksum=%lld\n",
           ok ? "PASS" : "FAIL", name, n, mode, sum);
    if (!ok) failures++;

    free(units);
    free(credited);
    free(term);
}

int main(void)
{
    const long long sizes[] = { 0, 1, 2, 3, 15, 16, 17, 1000, 100000 };
    const int modes = 5;

    for (size_t s = 0; s < sizeof(sizes) / sizeof(sizes[0]); s++) {
        for (int m = 0; m < modes; m++) {
            check("cross-check", sizes[s], m);
        }
    }

    if (failures) {
        printf("\n%d test(s) FAILED\n", failures);
        return 1;
    }
    printf("\nAll correctness tests passed.\n");
    return 0;
}
