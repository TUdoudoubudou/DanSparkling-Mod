@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Starting DanSparkling offline backend (console mode)...
start "DanSparkling Mock Server" python "%~dp0server.py"
timeout /t 2 /nobreak >nul
start "" "%~dp0..\DanSparkling.exe"
echo Game launched. Keep the server window open.
pause
