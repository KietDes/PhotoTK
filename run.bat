@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist .venv (
  echo Lan dau chay: dang cai dat moi truong...
  python -m venv .venv || (echo Can cai Python 3.10+ tu python.org & pause & exit /b 1)
  .venv\Scripts\python -m pip install -q -r requirements.txt
)
start "" .venv\Scripts\pythonw -m phototk
