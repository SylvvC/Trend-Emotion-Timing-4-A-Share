@echo off
chcp 65001 >nul
call conda activate base
setlocal enabledelayedexpansion

echo =====================================================
echo        TET选择性多时间框架监控启动器
echo =====================================================
echo.

echo 支持的时间框架:
echo [1] 15m  - 15分钟
echo [2] 30m  - 30分钟
echo [3] 1h   - 1小时
echo [4] 2h   - 2小时
echo [5] 4h   - 4小时
echo [6] 1d   - 1天
echo.

echo 预设组合:
echo [A] 短期监控 - 15m + 30m + 1h
echo [B] 中期监控 - 1h + 2h + 4h
echo [C] 全周期监控 - 15m + 30m + 1h + 2h + 4h
echo [D] 长期监控 - 4h + 1d
echo [E] 自定义选择
echo.

set /p choice="请选择启动方案 (1-6, A-E): "

set "SELECTED_TIMEFRAMES="

if /i "%choice%"=="A" (
    set "SELECTED_TIMEFRAMES=15m 30m 1h"
    echo 已选择: 短期监控组合
) else if /i "%choice%"=="B" (
    set "SELECTED_TIMEFRAMES=1h 2h 4h"
    echo 已选择: 中期监控组合
) else if /i "%choice%"=="C" (
    set "SELECTED_TIMEFRAMES=15m 30m 1h 2h 4h"
    echo 已选择: 全周期监控组合
) else if /i "%choice%"=="D" (
    set "SELECTED_TIMEFRAMES=4h 1d"
    echo 已选择: 长期监控组合
) else if /i "%choice%"=="E" (
    echo.
    echo 自定义选择模式:
    echo 请输入要监控的时间框架 (用空格分隔)
    echo 例如: 15m 1h 4h
    echo 支持: 15m 30m 1h 2h 4h 1d
    echo.
    set /p "SELECTED_TIMEFRAMES=请输入时间框架: "
) else if "%choice%"=="1" (
    set "SELECTED_TIMEFRAMES=15m"
) else if "%choice%"=="2" (
    set "SELECTED_TIMEFRAMES=30m"
) else if "%choice%"=="3" (
    set "SELECTED_TIMEFRAMES=1h"
) else if "%choice%"=="4" (
    set "SELECTED_TIMEFRAMES=2h"
) else if "%choice%"=="5" (
    set "SELECTED_TIMEFRAMES=4h"
) else if "%choice%"=="6" (
    set "SELECTED_TIMEFRAMES=1d"
) else (
    echo ❌ 无效选择，退出
    goto :end
)

if "%SELECTED_TIMEFRAMES%"=="" (
    echo ❌ 未选择任何时间框架，退出
    goto :end
)

echo.
echo 将要启动的时间框架:
for %%t in (%SELECTED_TIMEFRAMES%) do (
    echo   ✅ %%t
)
echo.

set /p confirm="确认启动? (y/n): "
if /i not "%confirm%"=="y" goto :end

echo.
echo 正在启动监控服务...
echo.

:: 计算启动间隔（避免同时启动太多服务）
set /a "DELAY_BETWEEN_SERVICES=5"
set /a "DELAY_BETWEEN_TIMEFRAMES=8"

for %%t in (%SELECTED_TIMEFRAMES%) do (
    echo =====================================================
    echo 启动 %%t 时间框架服务
    echo =====================================================

    echo 1. 数据更新服务 (%%t)
    start "TET-Data-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title [%%t] 数据更新 & echo 启动%%t数据更新服务... & python services\real_time_data_updater.py --timeframe %%t --interval 180 & echo. & echo %%t数据更新服务已停止 & pause"

    timeout /t %DELAY_BETWEEN_SERVICES% /nobreak > nul

    echo 2. 信号扫描服务 (%%t)
    start "TET-Scanner-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title [%%t] 信号扫描 & echo 启动%%t信号扫描服务... & python services\fast_scanner.py --timeframe %%t --interval 60 & echo. & echo %%t信号扫描服务已停止 & pause"

    timeout /t %DELAY_BETWEEN_SERVICES% /nobreak > nul

    echo 3. 信号面板 (%%t)
    start "TET-Panel-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title [%%t] 信号面板 & echo 启动%%t信号面板... & python services\signal_dashboard.py --timeframe %%t --interval 15 & echo. & echo %%t信号面板已停止 & pause"

    echo ✅ %%t 服务启动完成
    echo.

    timeout /t %DELAY_BETWEEN_TIMEFRAMES% /nobreak > nul
)

echo.
echo =====================================================
echo            多时间框架监控启动完成！
echo =====================================================

echo.
echo 📊 启动榜单API服务...
start "TET-API" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title 榜单API服务 & echo 启动榜单API服务... & python services\leaderboard_api.py --port 8080 & echo. & echo 榜单API服务已停止 & pause"

echo.
echo 🎯 所有服务已启动！
echo.
echo 服务窗口标识:
for %%t in (%SELECTED_TIMEFRAMES%) do (
    echo   [%%t] 数据更新  - TET-Data-%%t
    echo   [%%t] 信号扫描  - TET-Scanner-%%t
    echo   [%%t] 信号面板  - TET-Panel-%%t
    echo.
)

echo API访问地址:
echo   http://localhost:8080/docs           - API文档
echo   http://localhost:8080/leaderboard/html - 网页榜单
echo.
echo API查询示例:
for %%t in (%SELECTED_TIMEFRAMES%) do (
    echo   http://localhost:8080/leaderboard/buy?timeframe=%%t
)
echo.

echo 💡 提示:
echo   - 每个时间框架的数据完全独立
echo   - 可通过窗口标题识别不同时间框架
echo   - Ctrl+C 可停止对应服务
echo.

:end
pause