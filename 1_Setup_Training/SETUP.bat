@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === PhotoTK SETUP: hoc gu mau + dong goi TKUP_Photo_Share ===
python -m pip install -q -r requirements.txt
python tools\build_app.py %*
pause
