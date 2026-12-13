@echo off
REM build_windows.bat - Windows x64 build with NASM + MinGW-w64 GCC.
REM For Visual Studio, see the README (use the same NASM command and add
REM tally.obj to the project).

nasm -f win64 -DWIN64 AssemblyProgram_ALCARAZ-DIWA-TAGLE.asm -o tally.obj
if errorlevel 1 exit /b 1

gcc -O2 -Wall -Wextra -std=c11 -o benchmark.exe CProgram_ALCARAZ-DIWA-TAGLE.c tally.obj
if errorlevel 1 exit /b 1

echo.
echo Build OK. Run: benchmark.exe --runs 5 --csv native_results.csv
