@echo off
REM DOMA Research — Software Version Recorder (Windows)
REM Run from the root of your DOMA RESEARCH folder:
REM   scripts\setup\record_versions.bat
REM
REM Output is printed to console AND saved to logs\versions_YYYYMMDD.txt

REM Build date-stamped filename
for /f "tokens=1-3 delims=/ " %%a in ('date /t') do set TODAY=%%c%%a%%b
set LOGFILE=logs\versions_%TODAY%.txt

REM Make sure logs folder exists
if not exist logs mkdir logs

echo === DOMA Software Versions === > "%LOGFILE%"
echo Recorded: %DATE% %TIME% >> "%LOGFILE%"
echo. >> "%LOGFILE%"

echo === DOMA Software Versions ===
echo Recorded: %DATE% %TIME%
echo.

REM ── System ────────────────────────────────────────────────────
echo === System === >> "%LOGFILE%"
echo === System ===
ver >> "%LOGFILE%"
ver

REM ── Python ────────────────────────────────────────────────────
echo. >> "%LOGFILE%"
echo === Python === >> "%LOGFILE%"
echo === Python ===
python --version >> "%LOGFILE%" 2>&1
python --version 2>&1

REM ── pip packages (inside venv if active) ──────────────────────
echo. >> "%LOGFILE%"
echo === Python Packages === >> "%LOGFILE%"
echo === Python Packages ===
pip freeze >> "%LOGFILE%" 2>&1
pip freeze 2>&1

REM ── Docker ────────────────────────────────────────────────────
echo. >> "%LOGFILE%"
echo === Docker === >> "%LOGFILE%"
echo === Docker ===
docker --version >> "%LOGFILE%" 2>&1
docker --version 2>&1

REM ── Node ──────────────────────────────────────────────────────
echo. >> "%LOGFILE%"
echo === Node.js === >> "%LOGFILE%"
echo === Node.js ===
node --version >> "%LOGFILE%" 2>&1
node --version 2>&1

REM ── Ollama ────────────────────────────────────────────────────
echo. >> "%LOGFILE%"
echo === Ollama === >> "%LOGFILE%"
echo === Ollama ===
ollama --version >> "%LOGFILE%" 2>&1
ollama --version 2>&1

REM ── Git commits ───────────────────────────────────────────────
echo. >> "%LOGFILE%"
echo === Git Commits === >> "%LOGFILE%"
echo === Git Commits ===
echo DOMA: >> "%LOGFILE%"
echo DOMA:
git log --oneline -1 >> "%LOGFILE%" 2>&1
git log --oneline -1 2>&1

REM Benchmark repos (uncomment once cloned)
REM echo OSWorld: >> "%LOGFILE%"
REM git -C benchmarks\OSWorld log --oneline -1 >> "%LOGFILE%" 2>&1
REM echo TAC: >> "%LOGFILE%"
REM git -C benchmarks\TheAgentCompany log --oneline -1 >> "%LOGFILE%" 2>&1

echo.
echo =============================================
echo Versions saved to: %LOGFILE%
echo =============================================
pause
