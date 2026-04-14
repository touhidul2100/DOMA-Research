"""
DOMA Research — Token Logging Middleware
src/logging/token_logger.py

Sits between the agent and LLM APIs, recording every call as a JSONL record.
Supports OpenAI, Anthropic, and self-hosted Ollama (cost = $0).

This is the most critical component — without accurate per-step token logging,
CostTrace-100 has no data.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Pricing table (per 1M tokens).
# Ollama models are self-hosted → $0.00. Update cloud prices as they change.
# ---------------------------------------------------------------------------
PRICING = {
    # OpenAI
    "gpt-4.1-nano":  {"input": 0.10,  "output": 0.40},
    "gpt-4o-mini":   {"input": 0.15,  "output": 0.60},
    "gpt-4o":        {"input": 2.50,  "output": 10.0},
    "gpt-5":         {"input": 15.0,  "output": 75.0},
    # Anthropic
    "claude-haiku":  {"input": 0.80,  "output": 4.00},
    "claude-sonnet": {"input": 3.00,  "output": 15.0},
    "claude-opus":   {"input": 15.0,  "output": 75.0},
    # Ollama (self-hosted — always $0)
    "ollama":        {"input": 0.00,  "output": 0.00},
    "llama":         {"input": 0.00,  "output": 0.00},
    "qwen":          {"input": 0.00,  "output": 0.00},
    "mistral":       {"input": 0.00,  "output": 0.00},
    "phi":           {"input": 0.00,  "output": 0.00},
    "gemma":         {"input": 0.00,  "output": 0.00},
    "deepseek":      {"input": 0.00,  "output": 0.00},
}

# Map provider name → string used in log records
PROVIDER_CLOUD = {"openai", "anthropic"}
PROVIDER_LOCAL = {"ollama"}


class TokenLogger:
    """
    Wraps OpenAI, Anthropic, and Ollama API calls to log token usage per step.

    Usage:
        logger = TokenLogger(log_dir="data/raw-traces", task_id="osworld_chrome_042")

        # After any API call, log it:
        logger.log_call(
            model="ollama/llama3.2:3b",
            action_type="read_screen",
            action_desc="Parse visible text from screenshot",
            prompt_tokens=512,
            completion_tokens=80,
            success=True,
            latency_ms=340,
        )

        # Cloud model:
        logger.log_call(
            model="claude-sonnet-4-6-20260507",
            action_type="plan",
            action_desc="Generate next action plan",
            prompt_tokens=1847,
            completion_tokens=234,
            success=True,
            latency_ms=2340,
        )
    """

    def __init__(self, log_dir: str, task_id: str):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.task_id = task_id
        self.step_counter = 0
        self.log_file = self.log_dir / f"{task_id}.jsonl"

    def log_call(
        self,
        model: str,
        action_type: str,
        action_desc: str,
        prompt_tokens: int,
        completion_tokens: int,
        success: bool,
        latency_ms: float,
        error_msg: str = None,
        context_window_used: int = None,
        preceding_actions: list = None,
    ) -> dict:
        self.step_counter += 1
        provider = self._infer_provider(model)
        cost = self._compute_cost(model, prompt_tokens, completion_tokens)

        record = {
            "task_id": self.task_id,
            "step_number": self.step_counter,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model,
            "provider": provider,
            "is_local": provider == "ollama",
            "action_type": action_type,
            "action_description": action_desc,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "cost_usd": round(cost, 6),
            "latency_ms": latency_ms,
            "success": success,
            "error_message": error_msg,
            "context_window_used": context_window_used,
            "preceding_actions": preceding_actions or [],
        }

        with open(self.log_file, "a") as f:
            f.write(json.dumps(record) + "\n")

        return record

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _infer_provider(self, model: str) -> str:
        """
        Reliably infer provider from model string.
        Handles prefixed forms like 'ollama/llama3.2:3b' as well as bare names.
        """
        m = model.lower()
        # Explicit prefix (e.g. "ollama/llama3.2:3b")
        if m.startswith("ollama/"):
            return "ollama"
        # Anthropic
        if "claude" in m:
            return "anthropic"
        # OpenAI
        if m.startswith("gpt") or m.startswith("o1") or m.startswith("o3"):
            return "openai"
        # Known local model families (no prefix)
        local_families = ("llama", "qwen", "mistral", "phi", "gemma",
                          "deepseek", "codellama", "vicuna", "falcon")
        if any(m.startswith(fam) for fam in local_families):
            return "ollama"
        return "unknown"

    def _compute_cost(self, model: str, inp: int, out: int) -> float:
        """Match model name to pricing key and return cost in USD."""
        m = model.lower()
        # Strip 'ollama/' prefix before matching
        if m.startswith("ollama/"):
            m = m[len("ollama/"):]
        for key, prices in PRICING.items():
            if key in m:
                return (inp * prices["input"] + out * prices["output"]) / 1_000_000
        return 0.0  # Unknown model — add to PRICING table above

    def summary(self) -> dict:
        """Return aggregated stats for this task."""
        total_tokens = 0
        total_cost = 0.0
        local_tokens = 0
        cloud_tokens = 0
        steps = 0
        if self.log_file.exists():
            for line in open(self.log_file):
                r = json.loads(line)
                total_tokens += r["total_tokens"]
                total_cost += r["cost_usd"]
                steps += 1
                if r.get("is_local"):
                    local_tokens += r["total_tokens"]
                else:
                    cloud_tokens += r["total_tokens"]
        return {
            "task_id": self.task_id,
            "steps": steps,
            "total_tokens": total_tokens,
            "local_tokens": local_tokens,
            "cloud_tokens": cloud_tokens,
            "total_cost_usd": round(total_cost, 4),
        }
