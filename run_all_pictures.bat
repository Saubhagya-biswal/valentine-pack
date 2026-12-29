@echo off
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
if exist "output\redo_done.txt" goto build
echo Step 1 of 2: making 4 new pictures. About 2 minutes.
echo started> "output\redo_done.txt"
uv run python main.py --generate-all --art-only --redo 8,9,12,18 > "output\redo_log.txt" 2>&1
echo FINISHED>> "output\redo_log.txt"
:build
echo Step 2 of 2: making the four PDF files. About 5 minutes. No cost.
uv run python main.py --generate-all --dry-run > "output\build_log.txt" 2>&1
echo FINISHED>> "output\build_log.txt"
