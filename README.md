# 26CBARCHI-MCO1 — x86-64 Assembly vs C vs Python

**Course:** CBARCHI (Computer Architecture)
**Project:** Machine Project 1 — performance of the same function in x86-64
assembly, C and a high-level language
**Members:** Alcaraz · Diwa · Tagle

The project implements one data-intensive function from the Course Flowchart
Annotator in three languages, verifies that all three produce identical
output, and benchmarks them on arrays of **1,000,000**, **10,000,000** and
**100,000,000** elements.

The presentation is [`Presentation_ALCARAZ-DIWA-TAGLE.pdf`](Presentation_ALCARAZ-DIWA-TAGLE.pdf).

---

## 1. The function

```c
void tally_term_units(const uint8_t *units,
                      const uint8_t *credited,
                      const uint8_t *term,
                      long long      n,
                      long long     *termTotals);
```

For every placed course `i` in `[0, n)`:

```c
if (!credited[i])
    termTotals[term[i]] += units[i];
```

| Parameter | Type | Meaning |
| --- | --- | --- |
| `units` | `uint8_t[n]` | units earned by each course (1..5 in the benchmark) |
| `credited` | `uint8_t[n]` | `1` = already credited (counts 0 units), `0` = count normally |
| `term` | `uint8_t[n]` | term bucket of the course, `0..15` |
| `n` | `long long` | number of courses |
| `termTotals` | `long long[16]` | output totals per term; **must be zeroed by the caller** |

Time complexity is `O(n)`; extra space is `O(1)` (16 counters = 128 bytes).
The function is a conditional scatter-add: three parallel byte arrays are
streamed once and only a tiny bucket array is updated.

### Why this function

It is the most data-intensive operation in the model: the input grows with
the number of placed courses, while the output stays tiny. That makes it a
good probe for memory behaviour, branch prediction, compiler code generation
and interpreter overhead.

---

## 2. Repository layout

| Path | Contents |
| --- | --- |
| `AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm` | x86-64 NASM implementation (Win64 + System V ABI) |
| `CProgram_ALCARAZ-DIWA-TAGLE.c` | C implementation + benchmark harness |
| `PythonProgram_ALCARAZ-DIWA-TAGLE.py` | Python implementation + benchmark harness |
| `tests/test_correctness.c` | 45 cross-checks of C, branchless ASM and branchy ASM |
| `tests/branchless_bench.c` | Supporting branchy-vs-branchless experiment |
| `Makefile` | Linux build, test and benchmark targets |
| `build_windows.bat` | Windows x64 build with NASM + MinGW-w64 GCC |
| `results/` | Raw CSV measurements, summary and presentation charts |
| `tools/make_charts.py` | Regenerates the charts from `results/summary.csv` |
| `presentation/make_presentation.py` | Regenerates the PDF deck with ReportLab |

The generated binaries (`tally.o`, `benchmark`, `test_correctness`,
`branchless_bench`) are not source files and are ignored by git.

---

## 3. Implementations

### x86-64 assembly

The assembly implements the loop **branchlessly**:

```asm
.loop:
    movzx r10d, byte [rdx+rax]   ; credited[i]
    dec   r10d                   ; 0 -> -1, 1 -> 0
    and   r10b, byte [rcx+rax]   ; mask & units[i]
    movzx r10d, r10b
    movzx ebx, byte [r8+rax]     ; term[i]
    add   [r11+rbx*8], r10       ; totals[term] += units
    inc   rax
    cmp   rax, r9
    jl    .loop
```

A credited byte is `0` or `1`. `dec` turns it into `0xFFFFFFFF` or `0`, and
`and` turns the units into either the original value or zero. This avoids the
data-dependent branch that the C compiler emits.

The same source supports both calling conventions:

| Argument | Windows x64 | System V AMD64 (Linux) |
| --- | --- | --- |
| `units` | `RCX` | `RDI` |
| `credited` | `RDX` | `RSI` |
| `term` | `R8` | `RDX` |
| `n` | `R9` | `RCX` |
| `termTotals` | `[RSP+40]` | `R8` |

Build with `-DWIN64` for the Microsoft ABI, or without it for Linux.

### C

The C implementation is the direct, readable translation of the pseudocode.
It is compiled with `gcc -O2 -std=c11` and marked `noinline` so the measured
call is a real function call, like the call into the assembly object file.

### Python

The Python version uses `bytearray` for the three input arrays and a list for
the 16 counters. It uses `zip` to avoid manual indexing, but it still performs
one Python-level iteration per element. No NumPy is used: the experiment is
about the language and interpreter, not a compiled C library behind Python
syntax.

All three programs use the same **xorshift64** generator and seed
(`88172645463325252`) and the same data distribution:

* `units ∈ 1..5`
* `credited` is 1 for about 10% of courses
* `term ∈ 0..15`

The **checksum** (sum of the 16 term totals) is therefore directly comparable
across languages. Expected value is about `2.7 × n`; measured at 100M:
`270,074,027`.

---

## 4. Build and run

### Linux (System V ABI)

Requirements: `nasm`, `gcc`, `python3`.

```bash
make                # build the benchmark
make test           # 45 correctness checks
make bench          # run the benchmark, write results/native_results.csv
make branchless     # branchy vs branchless experiment at 100M
```

Manual equivalent:

```bash
nasm -f elf64 -O2 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.o
gcc -O2 -Wall -Wextra -std=c11 -o benchmark \
    CProgram_ALCARAZ-DIWA-TAGLE.c tally.o
./benchmark --runs 5 --csv results/native_results.csv
python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py --runs 5 \
    --csv results/python_results.csv
```

Benchmark options:

```text
./benchmark [--runs N] [--csv PATH] [size ...]
```

The default sizes are `1000000 10000000 100000000`.

### Windows x64

Requirements: NASM and either MinGW-w64 GCC or Visual Studio.

**MinGW-w64:**

```bat
build_windows.bat
benchmark.exe --runs 5 --csv native_results.csv
```

**Visual Studio (x64):**

1. Assemble the function:

   ```bat
   nasm -f win64 -DWIN64 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.obj
   ```

2. Create an empty **C** console project (x64 configuration).
3. Add `CProgram_ALCARAZ-DIWA-TAGLE.c` to the project.
4. Add `tally.obj` under **Linker → Input → Additional Dependencies** (or drag
   it into the project and set its item type to *Object File*).
5. Build and run.

`build_windows.bat` uses GCC, but the C source is standard C11 and also
compiles under MSVC.

### Python only

```bash
python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py
python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py --sizes 1000000 10000000
python3 PythonProgram_ALCARAZ-DIWA-TAGLE.py --runs 3 --csv python_results.csv
```

---

## 5. Benchmark methodology

* **Sizes:** 1M (3 MB of input), 10M (30 MB), 100M (300 MB).
* **Runs:** 5 measured runs per process, 3 independent processes for C/ASM;
  5 runs for Python. Tables report the mean.
* **Warm-up:** one untimed call per implementation; arrays are paged in first.
* **Order:** C, assembly and branchy assembly are rotated between runs so no
  implementation always runs with a warmer cache.
* **Pinning:** the benchmark was pinned to one P-core with
  `taskset -c 2` to reduce migration and frequency noise.
* **Timer:** `clock_gettime(CLOCK_MONOTONIC)` on Linux,
  `QueryPerformanceCounter` on Windows.
* **Verification:** after every measured run, the C, branchless ASM and
  branchy ASM totals are compared byte-for-byte. The Python checksum is
  compared across languages.

Measured environment:

| Item | Configuration |
| --- | --- |
| CPU | Intel Core i5-13420H (4 P-cores + 4 E-cores, 12 threads) |
| Caches | L1d 320 KiB, L2 7 MiB, L3 12 MiB |
| Memory | 15 GB |
| OS | CachyOS Linux, kernel 7.3.8, x86-64 |
| C compiler | gcc 16.2.1, `-O2 -Wall -Wextra -std=c11` |
| Assembler | NASM 3.02, `-f elf64 -O2` |
| Python | CPython 3.14.10, pure Python loop |

---

## 6. Results

Mean execution time (milliseconds):

| n | C | Assembly | Python | C / ASM | Python / ASM |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000,000 | 1.344 | 0.482 | 34.365 | 2.79× | 71.2× |
| 10,000,000 | 13.527 | 4.781 | 328.123 | 2.83× | 68.6× |
| 100,000,000 | 135.727 | 48.199 | 3,318.294 | 2.82× | 68.8× |

Per-element cost at 100M: **0.48 ns** (assembly), **1.36 ns** (C),
**33.2 ns** (Python). All three scale linearly; the ratios are constant.

Raw data: `results/native_run1.csv` … `native_run3.csv` (three independent
processes), `results/python_results.csv`, the averaged
`results/native_results.csv`, and the combined `results/summary.csv`.

### Interpretation

* The loop is **compute-bound**, not memory-bound: per-element time is flat
  from 3 MB (fits in L3) to 300 MB (does not).
* C `-O2` keeps `if (!credited[i])` as a branch. With 10% random credited,
  about one in ten iterations mispredicts. The assembly version uses
  `dec + and` and executes one scatter-add every iteration.
* A **branchless C rewrite** (`units[i] * (credited[i] ^ 1)`) reaches
  **50.6 ms** at 100M — about 4% slower than the assembly's 48.8 ms. So the main win
  is the branchless formulation, which assembly makes explicit; the compiler
  does not choose it for the readable C loop.
* Python is **68.8×** slower than assembly and **24.4×** slower than C at
  100M. The gap is interpreter overhead per element (bytecode dispatch,
  tuple unpacking, boxing, list indexing), not extra memory traffic.
* Caveat: if `credited` were 0% or 100%, the branch would be highly
  predictable and the C/ASM gap would shrink. Results are for one laptop CPU
  and one compiler; absolute times and ratios will vary on other systems.

---

## 7. Correctness

`make test` builds and runs `tests/test_correctness.c`:

* 9 array lengths: `0, 1, 2, 3, 15, 16, 17, 1000, 100000`
* 5 data patterns: mixed, all credited, none credited, maximum term,
  alternating first/last term
* 45 cases total
* C, branchless ASM and branchy ASM totals compared byte-for-byte
* Edge cases: `n = 0`, all-credited (all buckets must remain zero),
  `term = 15`

Expected output ends with:

```text
All correctness tests passed.
```

The Python checksums match the C/ASM checksums exactly at all three benchmark
sizes.

---

## 8. Regenerating the charts and deck

After collecting the raw CSVs, combine the three native runs with the Python
run and rebuild the charts and deck:

```bash
python3 tools/combine_results.py   # writes native_results.csv + summary.csv
python3 tools/make_charts.py       # requires matplotlib and Pillow
python3 presentation/make_presentation.py   # requires reportlab and Pillow
```

or, from the Makefile:

```bash
make summary   # combine the CSVs
make charts    # regenerate results/chart_*.png
make deck      # regenerate the PDF
```

The script writes `Presentation_ALCARAZ-DIWA-TAGLE.pdf` in the project root.
It reads the three chart PNGs from `results/`; the numerical values on the
slides are written inline in `presentation/make_presentation.py` (the deck is
a report of the measured run, not a live dashboard). If you re-run the
benchmark with different hardware or sizes, update those values before
rebuilding the deck.

---

## 9. Submission checklist

- [x] `AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm` — x86-64 assembly, callable from C
- [x] `CProgram_ALCARAZ-DIWA-TAGLE.c` — C implementation and benchmark harness
- [x] `PythonProgram_ALCARAZ-DIWA-TAGLE.py` — Python implementation and benchmark
- [x] `tests/` — correctness and branchless experiments
- [x] `results/` — raw CSV measurements, summary, charts
- [x] `Presentation_ALCARAZ-DIWA-TAGLE.pdf` — 17-slide presentation
- [x] `README.md` — build, methodology and analysis
