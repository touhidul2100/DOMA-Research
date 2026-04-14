"""
DOMA Research — Cost Monitoring Dashboard
scripts/utils/cost_monitor.py

Run after every batch to catch cost anomalies early.
Usage: python scripts/utils/cost_monitor.py
"""

import json
import glob
from collections import defaultdict

total_cost = 0.0
total_tokens = 0
task_costs = defaultdict(float)
task_steps = defaultdict(int)
model_costs = defaultdict(float)

log_files = glob.glob("data/raw-traces/*.jsonl")

if not log_files:
    print("No log files found in data/raw-traces/")
    print("Run some experiments first, then check back here.")
    exit(0)

for f in log_files:
    for line in open(f):
        r = json.loads(line)
        total_cost += r["cost_usd"]
        total_tokens += r["total_tokens"]
        task_costs[r["task_id"]] += r["cost_usd"]
        task_steps[r["task_id"]] += 1
        model_costs[r.get("model", "unknown")] += r["cost_usd"]

print("=" * 50)
print("  DOMA Cost Monitor")
print("=" * 50)
print(f"  Total cost:       ${total_cost:.4f}")
print(f"  Total tokens:     {total_tokens:,}")
print(f"  Tasks logged:     {len(task_costs)}")
avg_cost = total_cost / max(len(task_costs), 1)
avg_steps = sum(task_steps.values()) / max(len(task_steps), 1)
print(f"  Avg cost/task:    ${avg_cost:.4f}")
print(f"  Avg steps/task:   {avg_steps:.1f}")

print("\n  Cost by model:")
for model, cost in sorted(model_costs.items(), key=lambda x: -x[1]):
    print(f"    {model}: ${cost:.4f}")

print("\n  Top 5 most expensive tasks:")
for tid, c in sorted(task_costs.items(), key=lambda x: -x[1])[:5]:
    print(f"    {tid}: ${c:.4f} ({task_steps[tid]} steps)")

print("=" * 50)
