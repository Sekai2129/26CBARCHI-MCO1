# Makefile - Linux / System V AMD64 build
#
#   make          build the benchmark
#   make test     build and run the correctness tests
#   make bench    run the benchmark and write results/native_results.csv
#   make clean

CC      ?= gcc
NASM    ?= nasm
CFLAGS  ?= -O2 -Wall -Wextra -std=c11
ASFLAGS ?= -f elf64 -O2

ASM_SRC := AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm
C_SRC   := CProgram_ALCARAZ-DIWA-TAGLE.c
OBJ     := tally.o

.PHONY: all test bench branchless summary charts deck clean

all: benchmark

$(OBJ): $(ASM_SRC)
	$(NASM) $(ASFLAGS) $< -o $@

benchmark: $(C_SRC) $(OBJ)
	$(CC) $(CFLAGS) -o $@ $(C_SRC) $(OBJ)

test_correctness: tests/test_correctness.c $(C_SRC) $(OBJ)
	$(CC) $(CFLAGS) -DTALLY_NO_MAIN -o $@ tests/test_correctness.c $(C_SRC) $(OBJ)

branchless_bench: tests/branchless_bench.c $(C_SRC) $(OBJ)
	$(CC) $(CFLAGS) -DTALLY_NO_MAIN -o $@ tests/branchless_bench.c $(C_SRC) $(OBJ)

test: test_correctness
	./test_correctness

branchless: branchless_bench
	./branchless_bench 100000000 7

summary:
	python3 tools/combine_results.py

charts: summary
	python3 tools/make_charts.py

deck: charts
	python3 presentation/make_presentation.py

results:
	mkdir -p results

bench: benchmark | results
	./benchmark --runs 5 --csv results/native_results.csv

clean:
	rm -f $(OBJ) benchmark test_correctness branchless_bench tally.obj benchmark.exe
