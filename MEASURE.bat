@echo off
cd /d "%~dp0"
if not exist .venv\installed-v1 (
echo Run START.bat first.
pause
exit /b 1
)
.venv\Scripts\python.exe benchmark.py && .venv\Scripts\python.exe score.py
pause
