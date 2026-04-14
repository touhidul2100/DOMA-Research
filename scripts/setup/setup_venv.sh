#!/bin/bash
# DOMA Research — Python Virtual Environment Setup
# Run this script from the root of the doma-research directory.
# Usage: bash scripts/setup/setup_venv.sh

set -e

echo "=== DOMA Research Environment Setup ==="

# Check Python version (3.11+ required)
PYTHON_BIN=$(command -v python3.11 || command -v python3 || command -v python)
PYTHON_VERSION=$($PYTHON_BIN --version 2>&1)
echo "Python: $PYTHON_VERSION"

# Create virtual environment
echo "Creating virtual environment..."
$PYTHON_BIN -m venv venv

# Activate it
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# ── Core cloud API packages ───────────────────────────────────────────────────
echo "Installing cloud API packages (OpenAI, Anthropic)..."
pip install openai anthropic

# ── Ollama Python client ──────────────────────────────────────────────────────
# Used for direct Ollama API calls (health checks, model listing).
# Ollama also supports the OpenAI-compatible /v1 endpoint,
# so the 'openai' package above works for inference too.
echo "Installing Ollama client..."
pip install ollama

# ── Research & data packages ──────────────────────────────────────────────────
echo "Installing research packages..."
pip install python-dotenv pandas numpy \
  matplotlib seaborn scikit-learn \
  jsonlines tqdm requests pyyaml

# ── ML / fine-tuning packages (for STC DeBERTa training in Phase 3) ───────────
echo "Installing ML packages (transformers, torch)..."
pip install transformers datasets
# Install PyTorch — CPU version by default.
# If you have a local GPU, replace this with the appropriate CUDA build:
#   pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install torch --index-url https://download.pytorch.org/whl/cpu

# ── Save requirements ─────────────────────────────────────────────────────────
pip freeze > requirements.txt
echo "requirements.txt updated."

echo ""
echo "=== Setup complete ==="
echo "Activate your venv:      source venv/bin/activate"
echo "Test all API access:     python scripts/setup/test_api_access.py"
echo ""
echo "Recommended Ollama models to pull (run on your Ollama host):"
echo "  ollama pull llama3.2:3b    # T2 — fast, ~2 GB"
echo "  ollama pull qwen2.5:7b     # T2 alt — better reasoning, ~5 GB"
echo "  ollama pull llama3.1:8b    # T3 local fallback, ~5 GB"
