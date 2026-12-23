@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Cleaning up any old mock server on port 8080...
for /f "tokens=5" %%P in ('netstat -ano ^| findstr "127.0.0.1:8080" ^| findstr "LISTENING"') do (
    echo   killing old PID %%P
    taskkill /PID %%P /F >nul 2>&1
)
timeout /t 1 /nobreak >nul
echo Starting DanSparkling offline backend...
start "DanSparkling Mock Server" /min pythonw "%~dp0server.py"
echo Waiting for server...
timeout /t 2 /nobreak >nul
echo Launching game...
start "" "%~dp0..\DanSparkling.exe"
echo.
echo Game launched. The server runs minimized in the background.
echo To stop it later, close the "DanSparkling Mock Server" window, or run cleanup.bat
timeout /t 5 /nobreak >nul
