# DOMA Research — Phase 1B: Technical Environment

> **Dynamic Orchestration with Model Allocation (DOMA)**
> A framework for cost-efficient agentic task execution via sub-task classification and model routing.

---

## Project Structure

```
doma-research/
├── src/
│   ├── classifier/       ← Sub-Task Classifier (STC) — DeBERTa-based
│   ├── router/           ← Model Router (MR)
│   ├── verifier/         ← Quality Verifier (QV)
│   ├── pipeline/         ← DOMA orchestration pipeline
│   └── logging/          ← Token logging middleware (token_logger.py)
├── data/
│   ├── costtrace-100/    ← Final annotated dataset (100 tasks × ~30 steps)
│   ├── raw-traces/       ← Raw execution traces (JSONL, git-ignored)
│   └── annotations/      ← Annotation guidelines & labels
├── experiments/
│   ├── baselines/        ← Frontier, budget, RouteLLM, FrugalGPT baselines
│   ├── doma-runs/        ← DOMA full experiment runs
│   ├── ablations/        ← Ablation study results
│   └── results/          ← Processed results, tables, plots
├── paper/                ← Paper writing (LaTeX, figures, tables)
├── scripts/
│   ├── setup/            ← Environment setup & verification scripts
│   ├── evaluation/       ← Benchmark evaluation scripts
│   ├── analysis/         ← Analysis and plotting scripts
│   └── utils/            ← Utility scripts (cost_monitor.py, etc.)
├── benchmarks/           ← OSWorld, TAC, WorkArena clones (git-ignored)
├── configs/              ← Experiment & framework configuration files
├── logs/                 ← Runtime logs (git-ignored)
├── .env                  ← API keys & local config — NEVER commit this
├── .env.template         ← Template for .env
├── .gitignore
└── requirements.txt
```

---

## Model Pool

DOMA uses a 5-tier model pool. **T1 and T2 use your self-hosted Ollama** (free), T3–T5 use cloud APIs.

| Tier | Model | Provider | Cost / 1M tokens | Use Case |
|------|-------|----------|-----------------|----------|
| T1 | Rule-based scripts | None | $0.00 | Click, scroll, type, hotkeys |
| T2 | `llama3.2:3b` | **Ollama (local)** | **$0.00** | Read screen, parse text, locate UI |
| T2 alt | `qwen2.5:7b` | **Ollama (local)** | **$0.00** | T2 with better reasoning |
| T3 | `gpt-4o-mini` | OpenAI | ~$0.15 | Form filling, extraction, commands |
| T3 fallback | `llama3.1:8b` | **Ollama (local)** | **$0.00** | T3 offline fallback |
| T4 | `gpt-4o` | OpenAI | ~$2.50 | Summarisation, code debugging |
| T4 alt | `claude-sonnet-4-6` | Anthropic | ~$3.00 | T4 Anthropic alternative |
| T5 | `claude-opus-4-6` | Anthropic | ~$15.00 | Complex reasoning, novel planning |

Ollama uses the OpenAI-compatible `/v1` endpoint, so no special library is needed — the `openai` Python package talks to it directly.

---

## Quick Start (Windows)

### 1. Configure your environment

```
# In File Explorer, copy .env.template → .env
# Open .env in Notepad and fill in your keys:
#   OPENAI_API_KEY=sk-...
#   ANTHROPIC_API_KEY=sk-ant-...
#   OLLAMA_BASE_URL=http://localhost:11434
```

### 2. Pull Ollama models

```
ollama pull llama3.2:3b    # T2 — fast, ~2 GB
ollama pull qwen2.5:7b     # T2 alt — better reasoning, ~5 GB
ollama pull llama3.1:8b    # T3 local fallback, ~5 GB
```

### 3. Set up Python environment

**Option A — Double-click** `scripts\setup\setup_venv.bat` in File Explorer.

**Option B — PowerShell** (recommended, more readable output):
```powershell
# If you see "scripts disabled", run this once first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Then run:
cd "E:\DOMA RESEARCH"
.\scripts\setup\setup_venv.ps1
```

Activate the venv for future sessions:
```powershell
.\venv\Scripts\Activate.ps1      # PowerShell
# or
venv\Scripts\activate.bat        # Command Prompt
```

### 4. Test all API access (OpenAI + Anthropic + Ollama)

```powershell
python scripts\setup\test_api_access.py
```

### 5. Monitor costs at any time

```powershell
python scripts\utils\cost_monitor.py
```

### 6. Record software versions before each experiment phase

**Option A — Batch:**
```
scripts\setup\record_versions.bat
```
**Option B — PowerShell:**
```powershell
.\scripts\setup\record_versions.ps1
```
Output is saved automatically to `logs\versions_YYYYMMDD.txt`.

---

> **Note on `.sh` scripts:** The original setup guide uses Linux shell scripts.
> The `.bat` and `.ps1` files above are the Windows equivalents and do exactly the same thing.
> If you later run experiments on a Linux/WSL machine, the `.sh` versions are still in the same folder.

---

## Setup Checklist (Phase 1B)

See the full guide (`DOMA_Technical_Environment_Setup_Guide.html`) for detailed instructions.

| # | Section | Status |
|---|---------|--------|
| 1 | Hardware & OS Requirements | ☐ |
| 2 | Core Software Stack (Python, Docker, Node) | ☐ |
| 3 | Project Repository Structure | ✅ Done |
| 4 | API Configuration & Billing Alerts | ✅ Keys added |
| 5 | Benchmark Environments (OSWorld, TAC, WorkArena) | ☐ Clone pending |
| 6 | Agent Framework & OpenHands Setup | ☐ |
| 7 | Token Logging Middleware | ✅ Done (`src/logging/token_logger.py`) |
| 8 | Reproducibility & Configuration Management | ✅ Done |

---

## Key Files

| File | Purpose |
|------|---------|
| `configs/experiment_config.yaml` | All experiment parameters + full model pool |
| `configs/openhands_config.toml` | OpenHands LLM config (frontier / mid / local profiles) |
| `src/logging/token_logger.py` | Per-step token & cost logger (supports Ollama, OpenAI, Anthropic) |
| `scripts/utils/cost_monitor.py` | Cost dashboard across all experiment logs |
| `scripts/setup/test_api_access.py` | Connectivity test for all three providers |

---

## Cost Estimates

| Phase | Activity | Estimated Cost |
|-------|----------|---------------|
| Phase 1B | Setup & testing | ~$0–5 (use Ollama for tests) |
| Phase 2 | Data collection (100 tasks × frontier model) | ~$20–40 |
| Phase 3 | STC fine-tuning (DeBERTa on Colab) | ~$0 |
| Phase 4 | Full evaluation runs | ~$50–100 |

Set billing alerts: **OpenAI** at $50/$100/$150 with $200 hard limit. **Anthropic** at $50 increments.
Use Ollama (T2/T3) for any exploratory or non-critical runs to keep cloud costs near zero.

---

## Important Notes

- **Never commit `.env`** — API keys must stay local.
- **Back up `data/` daily** during active experiments — re-running costs real money.
- **Prefer Ollama for light tasks** — T2/T3 local models handle ~60–70% of sub-tasks at $0.
- **Record versions** before each phase with `record_versions.sh`.
- Apply for academic research credits from OpenAI and Anthropic **now** (2–6 week wait).
  - OpenAI: openai.com/form/researcher-access-program
  - Anthropic: academic-research@anthropic.com
