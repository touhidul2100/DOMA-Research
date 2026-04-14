@echo off
REM DOMA Research — Python Virtual Environment Setup (Windows)
REM Run from the root of your DOMA RESEARCH folder:
REM   scripts\setup\setup_venv.bat

echo === DOMA Research Environment Setup (Windows) ===
echo.

REM Check Python
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo ERROR: Python not found. Install from https://python.org and try again.
    pause
    exit /b 1
)
echo Python version:
python --version

REM Create virtual environment
echo.
echo Creating virtual environment...
python -m venv venv
IF ERRORLEVEL 1 (
    echo ERROR: Failed to create venv.
    pause
    exit /b 1
)

REM Activate
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Cloud API packages
echo.
echo Installing OpenAI and Anthropic packages...
pip install openai anthropic

REM Ollama Python client
echo Installing Ollama client...
pip install ollama

REM Research packages
echo Installing research packages...
pip install python-dotenv pandas numpy matplotlib seaborn scikit-learn jsonlines tqdm requests pyyaml

REM ML packages for Phase 3 STC fine-tuning
echo Installing ML packages (transformers, torch CPU)...
pip install transformers datasets
pip install torch --index-url https://download.pytorch.org/whl/cpu

REM Save requirements
pip freeze > requirements.txt
echo requirements.txt saved.

echo.
echo === Setup complete! ===
echo.
echo To activate venv next time, run:
echo   venv\Scripts\activate
echo.
echo Test your API connections:
echo   python scripts\setup\test_api_access.py
echo.
echo Recommended Ollama models to pull:
echo   ollama pull llama3.2:3b
echo   ollama pull qwen2.5:7b
echo   ollama pull llama3.1:8b
echo.
pause
