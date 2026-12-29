@echo off
cd /d "%~dp0"
rem Runs the five-picture demo once. Spending limits come from .env
if not exist "output" mkdir "output"
echo Making 5 Gemini pictures. Please wait, this window closes by itself...
(
  uv sync
  uv run python main.py --check-config
  uv run python main.py --demo
) > "output\run_log.txt" 2>&1
echo FINISHED>> "output\run_log.txt"
