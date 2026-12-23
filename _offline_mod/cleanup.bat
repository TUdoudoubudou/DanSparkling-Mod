@echo off
chcp 65001 >nul
echo Cleaning up DanSparkling mock server on port 8080...
for /f "tokens=5" %%P in ('netstat -ano ^| findstr "127.0.0.1:8080" ^| findstr "LISTENING"') do (
    echo   killing PID %%P
    taskkill /PID %%P /F >nul 2>&1
)
echo Done. Port 8080 is free.
timeout /t 2 /nobreak >nul
