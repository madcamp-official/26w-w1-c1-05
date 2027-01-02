@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
chcp 65001 >nul
set HOST=0.0.0.0
where py >nul 2>nul && (py -3 backend\server.py & goto end)
python backend\server.py
:end
pause
