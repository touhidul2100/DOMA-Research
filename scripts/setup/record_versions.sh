#!/bin/bash
# DOMA Research — Software Version Recorder
# scripts/setup/record_versions.sh
#
# Run at the start of each experiment phase.
# Include the output in your paper's supplementary materials.
#
# Usage: bash scripts/setup/record_versions.sh | tee logs/versions_$(date +%Y%m%d).txt

echo "=== System ==="
uname -a
python --version 2>&1 || python3 --version 2>&1
docker --version 2>&1 || echo "Docker not found"
node --version 2>&1 || echo "Node not found"

echo ""
echo "=== Python Packages ==="
pip freeze

echo ""
echo "=== Git Commits ==="
ROOT=$(git -C "$(dirname "$0")/../.." rev-parse --show-toplevel 2>/dev/null || echo "NOT A GIT REPO")
echo "DOMA root: $ROOT"
git -C "$ROOT" log --oneline -1 2>/dev/null || echo "(no commits yet)"

# Add benchmark repo commits once they are cloned:
# echo "OSWorld:"   && git -C benchmarks/OSWorld log --oneline -1
# echo "TAC:"       && git -C benchmarks/TheAgentCompany log --oneline -1
# echo "OpenHands:" && git -C benchmarks/OpenHands log --oneline -1
# echo "WorkArena:" && git -C benchmarks/WorkArena log --oneline -1

echo ""
echo "=== Timestamp ==="
date -u
