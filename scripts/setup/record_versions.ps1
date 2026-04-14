# DOMA Research — Software Version Recorder (PowerShell)
# Run from the root of your DOMA RESEARCH folder:
#   .\scripts\setup\record_versions.ps1
#
# Output is printed to console AND saved to logs\versions_YYYYMMDD.txt

$date     = Get-Date -Format "yyyyMMdd"
$logDir   = "logs"
$logFile  = "$logDir\versions_$date.txt"

if (!(Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }

function Log($msg) {
    Write-Host $msg
    Add-Content -Path $logFile -Value $msg
}

Set-Content -Path $logFile -Value ""   # clear/create file

Log "=== DOMA Software Versions ==="
Log "Recorded: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Log ""

# ── OS ────────────────────────────────────────────────────────
Log "=== Operating System ==="
$os = (Get-CimInstance Win32_OperatingSystem)
Log "$($os.Caption) — Build $($os.BuildNumber)"
Log ""

# ── Python ────────────────────────────────────────────────────
Log "=== Python ==="
try   { Log (python --version 2>&1) }
catch { Log "Python not found" }
Log ""

# ── pip packages ──────────────────────────────────────────────
Log "=== Python Packages (pip freeze) ==="
try   { pip freeze 2>&1 | ForEach-Object { Log $_ } }
catch { Log "pip not available" }
Log ""

# ── Docker ────────────────────────────────────────────────────
Log "=== Docker ==="
try   { Log (docker --version 2>&1) }
catch { Log "Docker not found" }
Log ""

# ── Node.js ───────────────────────────────────────────────────
Log "=== Node.js ==="
try   { Log (node --version 2>&1) }
catch { Log "Node not found" }
Log ""

# ── Ollama ────────────────────────────────────────────────────
Log "=== Ollama ==="
try   { Log (ollama --version 2>&1) }
catch { Log "Ollama not found or not in PATH" }
Log ""

# ── Git commits ───────────────────────────────────────────────
Log "=== Git Commits ==="
try {
    $commit = git log --oneline -1 2>&1
    Log "DOMA: $commit"
} catch {
    Log "DOMA: (no commits yet or git not found)"
}

# Benchmark repos — uncomment once cloned:
# try { Log "OSWorld: $(git -C benchmarks\OSWorld log --oneline -1 2>&1)" } catch {}
# try { Log "TAC:     $(git -C benchmarks\TheAgentCompany log --oneline -1 2>&1)" } catch {}
# try { Log "OpenHands: $(git -C benchmarks\OpenHands log --oneline -1 2>&1)" } catch {}

Log ""
Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "Versions saved to: $logFile" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
