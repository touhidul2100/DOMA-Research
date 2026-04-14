# DOMA Research — Python Virtual Environment Setup (PowerShell)
# Run from the root of your DOMA RESEARCH folder:
#   .\scripts\setup\setup_venv.ps1
#
# If you see "running scripts is disabled", run this once in PowerShell as Admin:
#   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

Write-Host "=== DOMA Research Environment Setup (Windows / PowerShell) ===" -ForegroundColor Cyan
Write-Host ""

# Check Python
try {
    $pyVersion = python --version 2>&1
    Write-Host "Python: $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python not found. Install from https://python.org" -ForegroundColor Red
    exit 1
}

# Create virtual environment
Write-Host ""
Write-Host "Creating virtual environment..." -ForegroundColor Yellow
python -m venv venv
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Failed to create venv." -ForegroundColor Red
    exit 1
}

# Activate
& .\venv\Scripts\Activate.ps1

# Upgrade pip
Write-Host "Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Cloud API packages
Write-Host ""
Write-Host "Installing OpenAI and Anthropic packages..." -ForegroundColor Yellow
pip install openai anthropic

# Ollama Python client
Write-Host "Installing Ollama client..." -ForegroundColor Yellow
pip install ollama

# Research packages
Write-Host "Installing research packages..." -ForegroundColor Yellow
pip install python-dotenv pandas numpy matplotlib seaborn scikit-learn `
            jsonlines tqdm requests pyyaml

# ML packages for Phase 3 STC fine-tuning
Write-Host "Installing ML packages (transformers, torch CPU)..." -ForegroundColor Yellow
pip install transformers datasets
pip install torch --index-url https://download.pytorch.org/whl/cpu

# Save requirements
pip freeze > requirements.txt
Write-Host "requirements.txt saved." -ForegroundColor Green

Write-Host ""
Write-Host "=== Setup complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "To activate the venv in future sessions:" -ForegroundColor Cyan
Write-Host "  .\venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Test your API connections:" -ForegroundColor Cyan
Write-Host "  python scripts\setup\test_api_access.py"
Write-Host ""
Write-Host "Recommended Ollama models to pull:" -ForegroundColor Cyan
Write-Host "  ollama pull llama3.2:3b   # T2 - fast, ~2 GB"
Write-Host "  ollama pull qwen2.5:7b    # T2 alt - better reasoning, ~5 GB"
Write-Host "  ollama pull llama3.1:8b   # T3 fallback, ~5 GB"
