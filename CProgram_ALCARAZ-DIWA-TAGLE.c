/*
 * main.c - CBARCHI machine project: C reference + benchmark harness.
 *
 * Two functions from the Course Flowchart Annotator, each implemented in
 * assembly (flowchart_asm.asm) and in C (here):
 *
 *   1. count_requisite_violations : how many prerequisite / corequisite rules are broken
 *   2. tally_term_units           : counted units per term (credited courses count 0)
 *
 * Build for x64 (not x86 / Win32).
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>/
#include <string.h>
#include <windows.h>

#define NUM_TERMS 16     /* term numbers are 0..15 */
#define RUNS      5      /* how many times the function is ran, each measurement is repeated and averaged */





 /* ---------- implemented in AssemblyProgram_ALCARAZ-DIWA.asm ---------- */;

extern void tally_term_units(const uint8_t* units,
    const uint8_t* credited,
    const uint8_t* term,
    long long n,
    long long* termTotals);





/* ---------- C Implementation of the Function ---------- */
/*
* 
* This function basically iterates through Credited array, and only adding a courses Units if it hasn't been credited yet, result is in termTotals where units 
* units are sorted into their respective terms.
* 
* 
* const uint8_t* units: an array of integers the size of 8 bits or 1 byte so traversing this in assembly will be easier, no need to multiply the index by a specific size
*                       Units are how many units a course counts for.
* 
* const uint8_t* credited: similar sizing concept, Credited only contains either a 1 or a 0, 1 for Credited 0 for not Credited.
* 
* 
* const uint8_t* term: The term location of where these units belong to.
*
* 
* long long n: the index / number of elements within the arrays
* 
* 
* long long* termTotals: The result array holding the total sum of units per term, termTotals[0] = 5 == 1st term 5 units
*/

void tally_term_units_c(const uint8_t* units,
    const uint8_t* credited,
    const uint8_t* term,
    long long n,
    long long* termTotals)
{
    for (long long i = 0; i < n; i++) {
        if (!credited[i]) {
            termTotals[term[i]] += units[i];
        }
    }
}





/* ---------- Helper Functions ---------- */

/* Small fast random number generator (xorshift64) with a fixed seed,
   so every run uses the same data. */
static uint64_t rng_state = 88172645463325252ULL;
static uint64_t next_rand(void)
{
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}


/* The following 2 functions are just for formatting the benchmark results and the timer in miliseconds, makes it easier to read and understand*/
static double now_ms(void)
{
    LARGE_INTEGER freq, counter;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&counter);
    return (double)counter.QuadPart * 1000.0 / (double)freq.QuadPart;
}

static void print_row(long long n, double c_ms, double asm_ms, int match)
{
    printf("%12lld | %10.3f | %10.3f | %7.2fx | %s\n",
        n, c_ms, asm_ms, c_ms / asm_ms, match ? "match" : "MISMATCH");
}








/* ---------- Benchmark Function ---------- */
static void bench_tally(long long n)
{
    //1. Allocate the 3 arrays
    uint8_t* units = malloc((size_t)n);
    uint8_t* credited = malloc((size_t)n);
    uint8_t* term = malloc((size_t)n);

    // Accompanying checker for if you still have space
    if (!units || !credited || !term) {
        printf("%12lld | not enough memory\n", n);
        free(units); free(credited); free(term);
        return;
    }


    // 2. Populate the arrays with random but still valid values i.e Units can only go from 1 to 5, 10% of Courses are credited to simulate an real flowchart in use,
    //    and values within Term can only go up to 15

    for (long long i = 0; i < n; i++) {
        uint64_t r = next_rand();
        units[i] = (uint8_t)((r % 5) + 1);                /* 1..5 units */
        credited[i] = (uint8_t)(((r >> 8) % 10) == 0);       /* about 10% credited */
        term[i] = (uint8_t)((r >> 16) % NUM_TERMS);
    }



    // 3. Result Arrays, this is the long long* termTotals found in the C implementation and the Assembly implementation, 
    // here there are 2, one for C and for Assembly
    long long c_totals[NUM_TERMS], asm_totals[NUM_TERMS];
    double c_total = 0, asm_total = 0;


    /* 4. Execute the Assembly and C functions 5 times
    *      1. Fill the C and Assembly Result Arrays with Zero to prevent previous results from carrying over to next runs
    *      2. Execute the Assembly and C functions 
    */     
    for (int run = 0; run < RUNS; run++) {
        memset(c_totals, 0, sizeof(c_totals));
        memset(asm_totals, 0, sizeof(asm_totals));

        double t0 = now_ms();
        tally_term_units_c(units, credited, term, n, c_totals);
        double t1 = now_ms();
        tally_term_units(units, credited, term, n, asm_totals);
        double t2 = now_ms();
        c_total += t1 - t0;
        asm_total += t2 - t1;
    }


    // This is to compare whether the C function and Assembly function produced the same results, this goes byte by byte.
    int match = (memcmp(c_totals, asm_totals, sizeof(c_totals)) == 0);



    // 5. Compute the unit total across all terms, used the Assembly Result Array for this.
    long long all_units = 0;
    for (int t = 0; t < NUM_TERMS; t++) {
        all_units += asm_totals[t];
    }



    //6. Print the average benchmark times and if they matched. 
    print_row(n, c_total / RUNS, asm_total / RUNS, match);
    printf("             counted units over all terms: %lld\n", all_units);

    free(units); free(credited); free(term);
}









/* ---------- Main ---------- */

int main()
{
    const long long sizes[] = { 1000000LL, 10000000LL, 100000000LL };
    const int count = (int)(sizeof(sizes) / sizeof(sizes[0]));

    printf("Averages of %d runs. Times are in milliseconds.\n\n", RUNS);

    printf("\nFunction 1: tally_term_units\n");
    printf("%12s | %10s | %10s | %8s | result\n", "array size", "C (ms)", "ASM (ms)", "C / ASM");
    for (int i = 0; i < count; i++) {
        bench_tally(sizes[i]);
    }

    return 0;
}