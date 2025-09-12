@echo off
echo 启动TET三服务架构...
echo.

echo 1. 启动后台数据更新服务...
start "TET-DataUpdater" cmd /c "python background_data_updater.py"

echo 2. 等待5秒让数据服务初始化...
timeout /t 5 /nobreak > nul

echo 3. 启动快速扫描服务...
start "TET-FastScanner" cmd /c "python fast_scanner.py"

echo 4. 启动信号展示面板...
start "TET-Dashboard" cmd /c "python signal_dashboard.py"

echo.
echo 所有服务已启动！
echo 请查看新打开的窗口：
echo - TET-DataUpdater: 后台数据更新
echo - TET-FastScanner: 快速信号扫描  
echo - TET-Dashboard: 实时信号面板
echo.
pause