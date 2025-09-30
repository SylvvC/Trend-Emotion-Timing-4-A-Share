@echo off
chcp 65001 >nul
echo =====================================================
echo        TET多时间框架监控停止器
echo =====================================================
echo.

echo 正在检查运行中的TET监控服务...
echo.

:: 显示当前运行的TET相关进程
echo 🔍 当前运行的TET服务:
tasklist /fi "WINDOWTITLE eq TET-*" /fo table 2>nul | find "python" >nul
if errorlevel 1 (
    echo   ❌ 未发现运行中的TET服务
) else (
    echo   ✅ 发现运行中的TET服务
)

echo.

echo 🔍 当前窗口列表:
for /f "tokens=1,2*" %%a in ('tasklist /fi "imagename eq cmd.exe" /fo csv ^| findstr /i "TET-"') do (
    echo   %%c
)

echo.
echo 停止选项:
echo [1] 停止所有TET数据更新服务
echo [2] 停止所有TET信号扫描服务
echo [3] 停止所有TET信号面板
echo [4] 停止榜单API服务
echo [5] 停止所有TET服务 (推荐)
echo [6] 强制终止所有Python进程 (谨慎使用)
echo [0] 退出
echo.

set /p choice="请选择操作 (0-6): "

if "%choice%"=="0" goto :end
if "%choice%"=="1" goto :stop_data
if "%choice%"=="2" goto :stop_scanner
if "%choice%"=="3" goto :stop_panel
if "%choice%"=="4" goto :stop_api
if "%choice%"=="5" goto :stop_all
if "%choice%"=="6" goto :kill_python
goto :invalid

:stop_data
echo 停止所有数据更新服务...
taskkill /f /fi "WINDOWTITLE eq TET-Data-*" 2>nul
echo ✅ 数据更新服务已停止
goto :end

:stop_scanner
echo 停止所有信号扫描服务...
taskkill /f /fi "WINDOWTITLE eq TET-Scanner-*" 2>nul
echo ✅ 信号扫描服务已停止
goto :end

:stop_panel
echo 停止所有信号面板...
taskkill /f /fi "WINDOWTITLE eq TET-Panel-*" 2>nul
echo ✅ 信号面板已停止
goto :end

:stop_api
echo 停止榜单API服务...
taskkill /f /fi "WINDOWTITLE eq TET-API" 2>nul
echo ✅ 榜单API服务已停止
goto :end

:stop_all
echo.
echo 🛑 停止所有TET监控服务...
echo.

echo 1. 停止数据更新服务...
taskkill /f /fi "WINDOWTITLE eq TET-Data-*" 2>nul

echo 2. 停止信号扫描服务...
taskkill /f /fi "WINDOWTITLE eq TET-Scanner-*" 2>nul

echo 3. 停止信号面板...
taskkill /f /fi "WINDOWTITLE eq TET-Panel-*" 2>nul
taskkill /f /fi "WINDOWTITLE eq TET-Dashboard-*" 2>nul

echo 4. 停止榜单API服务...
taskkill /f /fi "WINDOWTITLE eq TET-API" 2>nul

echo 5. 停止全局增强数据服务...
taskkill /f /fi "WINDOWTITLE eq TET-OI" 2>nul
taskkill /f /fi "WINDOWTITLE eq TET-LIQ" 2>nul
taskkill /f /fi "WINDOWTITLE eq TET-ORDERBOOK" 2>nul

echo 6. 停止其他TET相关服务...
taskkill /f /fi "WINDOWTITLE eq *DataUpdater*" 2>nul
taskkill /f /fi "WINDOWTITLE eq *FastScanner*" 2>nul
taskkill /f /fi "WINDOWTITLE eq *Dashboard*" 2>nul
taskkill /f /fi "WINDOWTITLE eq *LeaderboardAPI*" 2>nul

echo.
echo ✅ 所有TET监控服务已停止（包括全局增强数据服务）
goto :end

:kill_python
echo.
echo ⚠️  警告: 这将强制终止所有Python进程！
echo    这可能会影响其他正在运行的Python程序
echo.
set /p confirm="确认强制终止所有Python进程? (y/n): "
if /i not "%confirm%"=="y" goto :end

echo 强制终止所有Python进程...
taskkill /f /im python.exe 2>nul
taskkill /f /im pythonw.exe 2>nul
echo ✅ 所有Python进程已终止
goto :end

:invalid
echo ❌ 无效选择
goto :end

:end
echo.
echo 操作完成！
pause