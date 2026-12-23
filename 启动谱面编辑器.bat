@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   DanSparkling 谱面编辑器 (v0.8.0)
echo ============================================
echo.

REM --- 检测本地服务器是否已在 8080 端口运行 ---
netstat -ano | findstr "127.0.0.1:8080" | findstr "LISTENING" >nul 2>&1
if %errorlevel%==0 (
  echo [OK] 本地服务器已在运行，直接打开编辑器。
) else (
  echo [..] 正在启动本地服务器...
  start "DanSparkling Mock Server" /min pythonw "%~dp0_offline_mod\server.py"
  timeout /t 2 /nobreak >nul
  echo [OK] 本地服务器已启动。
)

echo [..] 正在打开谱面编辑器...
start "" "http://127.0.0.1:8080/editor/"
echo.
echo 编辑器已在浏览器打开。若状态栏显示「已连接游戏本地服务器」，
echo 则新建/保存/删除都会直接写入游戏目录，重启游戏即可读取。
echo 本窗口可关闭；服务器会在后台继续运行。
timeout /t 4 /nobreak >nul
