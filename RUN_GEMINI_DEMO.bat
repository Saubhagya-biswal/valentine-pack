@echo off
cd /d "%~dp0"
echo ============================================
echo   Mission Valentine - 5 Gemini pictures
echo ============================================
where uv >nul 2>nul
if errorlevel 1 (
  echo uv is not installed. See README.md
  pause
  exit /b 1
)
if not exist ".env" (
  echo There is no .env file in this folder.
  echo Copy .env.example to .env and put your Gemini key in it.
  pause
  exit /b 1
)
uv sync
if errorlevel 1 goto failed
uv run python main.py --check-config
echo.
uv run python main.py --estimate-cost
echo.
choice /c YN /m "This will spend money on your Gemini account. Continue"
if errorlevel 2 exit /b 0
uv run python main.py --demo
echo.
if exist "output\demo\Claude_vs_Gemini.png" start "" "output\demo\Claude_vs_Gemini.png"
echo Finished. If you see FAILED above, send that text to Claude. Never send the key.
pause
exit /b 0
:failed
echo Setup failed. Send the text above to Claude. Never send the key.
pause
exit /b 1
