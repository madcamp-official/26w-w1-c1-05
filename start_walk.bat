@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
chcp 65001 >nul
where py >nul 2>nul && (py -3 backend\server.py & goto end)
python backend\server.py
:end
pause
