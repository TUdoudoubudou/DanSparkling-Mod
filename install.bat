@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3 was not found in PATH.
    echo Install Python 3 and tick "Add python.exe to PATH", then run install.bat again.
    pause
    exit /b 1
)
python "%~dp0mod_install.py"
pause
