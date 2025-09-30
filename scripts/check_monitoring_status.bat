@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo =====================================================
echo        TET多时间框架监控状态检查器
echo =====================================================
echo.

echo 🔍 检查运行中的TET服务...
echo.

:: 检查各类服务的运行状态
set "DATA_COUNT=0"
set "SCANNER_COUNT=0"
set "PANEL_COUNT=0"
set "API_COUNT=0"

echo 📊 数据更新服务:
for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-Data-*" /fo csv 2^>nul ^| find "python"') do (
    set /a DATA_COUNT+=1
    echo   ✅ %%i
)
if %DATA_COUNT%==0 echo   ❌ 无运行中的数据更新服务

echo.
echo 🔍 信号扫描服务:
for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-Scanner-*" /fo csv 2^>nul ^| find "python"') do (
    set /a SCANNER_COUNT+=1
    echo   ✅ %%i
)
if %SCANNER_COUNT%==0 echo   ❌ 无运行中的信号扫描服务

echo.
echo 📈 信号面板服务:
for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-Panel-*" /fo csv 2^>nul ^| find "python"') do (
    set /a PANEL_COUNT+=1
    echo   ✅ %%i
)
if %PANEL_COUNT%==0 echo   ❌ 无运行中的信号面板服务

echo.
echo 🌐 API服务:
for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-API" /fo csv 2^>nul ^| find "python"') do (
    set /a API_COUNT+=1
    echo   ✅ %%i
)
if %API_COUNT%==0 echo   ❌ 无运行中的API服务

echo.
echo 🔧 全局增强数据服务:
set "GLOBAL_COUNT=0"

for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-OI" /fo csv 2^>nul ^| find "python"') do (
    set /a GLOBAL_COUNT+=1
    echo   ✅ OI服务运行中
)

for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-LIQ" /fo csv 2^>nul ^| find "python"') do (
    set /a GLOBAL_COUNT+=1
    echo   ✅ Liquidation服务运行中
)

for /f "tokens=*" %%i in ('tasklist /fi "WINDOWTITLE eq TET-ORDERBOOK" /fo csv 2^>nul ^| find "python"') do (
    set /a GLOBAL_COUNT+=1
    echo   ✅ Orderbook服务运行中
)

if %GLOBAL_COUNT%==0 echo   ❌ 无运行中的全局增强数据服务

echo.
echo =====================================================
echo                   状态总览
echo =====================================================
echo.
echo 📊 数据更新服务: %DATA_COUNT% 个
echo 🔍 信号扫描服务: %SCANNER_COUNT% 个
echo 📈 信号面板服务: %PANEL_COUNT% 个
echo 🌐 API服务:      %API_COUNT% 个
echo 🔧 全局增强服务: %GLOBAL_COUNT% 个
echo.

set /a TOTAL_SERVICES=%DATA_COUNT%+%SCANNER_COUNT%+%PANEL_COUNT%+%API_COUNT%+%GLOBAL_COUNT%
echo 🎯 总计运行服务: %TOTAL_SERVICES% 个

echo.
if %TOTAL_SERVICES% gtr 0 (
    echo ✅ TET监控系统正在运行
    echo.
    echo 💡 提示:
    echo   - 完整的时间框架监控需要3个服务 (数据+扫描+面板)
    echo   - API服务为所有时间框架提供统一接口
    echo   - 全局增强服务(OI/LIQ/ORDERBOOK)为所有时间框架提供增强数据
    echo   - 可通过窗口标题识别不同时间框架的服务
) else (
    echo ❌ TET监控系统未运行
    echo.
    echo 💡 启动建议:
    echo   - 运行 start_selective_monitoring.bat 启动监控
    echo   - 或运行 start_multi_timeframe_monitoring.bat 启动全量监控
)

echo.
echo 🌐 API测试:
echo   访问 http://localhost:8080/health 检查API状态
echo   访问 http://localhost:8080/docs 查看API文档
echo   访问 http://localhost:8080/leaderboard/html 查看网页榜单

echo.
pause