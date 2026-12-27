@echo off
setlocal
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto deps
where py >nul 2>&1
if errorlevel 1 goto python
py -3.12 -m venv .venv
if not errorlevel 1 goto deps
:python
python -m venv .venv || goto failed
:deps
if exist .venv\installed-v1 goto run
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt || goto failed
.venv\Scripts\python.exe -m pip install --only-binary=:all: --no-deps gt-all-minilm-l6-v2==0.1.0 || goto failed
echo OK>.venv\installed-v1
:run
.venv\Scripts\python.exe app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Use 64-bit Python 3.12 and internet for the first setup. See README.md.
pause
exit /b 1
