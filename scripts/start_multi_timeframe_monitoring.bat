@echo off
chcp 65001 >nul
call conda activate base
setlocal enabledelayedexpansion

echo =====================================================
echo        TET多时间框架监控启动器
echo =====================================================
echo.

:: 定义要监控的时间框架列表
set "TIMEFRAMES=15m 30m 1h 2h 4h"

echo 即将启动以下时间框架的监控:
for %%t in (%TIMEFRAMES%) do (
    echo   %%t
)
echo.

set /p confirm="确认启动多时间框架监控? (y/n): "
if /i not "%confirm%"=="y" goto :end

echo.
echo 正在启动多时间框架监控服务...
echo.

:: 启动每个时间框架的完整监控服务
for %%t in (%TIMEFRAMES%) do (
    echo =====================================================
    echo 启动 %%t 时间框架监控服务
    echo =====================================================

    echo 1. 启动数据更新服务 (%%t)...
    start "DataUpdater-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title DataUpdater-%%t & python services\real_time_data_updater.py --timeframe %%t --interval 180 & echo %%t数据更新服务已停止 & pause"

    timeout /t 3 /nobreak > nul

    echo 2. 启动快速扫描服务 (%%t)...
    start "FastScanner-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title FastScanner-%%t & python services\fast_scanner.py --timeframe %%t --interval 60 & echo %%t快速扫描服务已停止 & pause"

    timeout /t 2 /nobreak > nul

    echo 3. 启动信号面板 (%%t)...
    start "Dashboard-%%t" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title Dashboard-%%t & python services\signal_dashboard.py --timeframe %%t --interval 10 & echo %%t信号面板已停止 & pause"

    echo ✅ %%t 时间框架服务启动完成
    echo.
    timeout /t 3 /nobreak > nul
)

echo.
echo =====================================================
echo          多时间框架监控启动完成！
echo =====================================================
echo.
echo 已启动的服务窗口:
for %%t in (%TIMEFRAMES%) do (
    echo   DataUpdater-%%t  : %%t数据更新服务
    echo   FastScanner-%%t  : %%t信号扫描服务
    echo   Dashboard-%%t    : %%t信号面板
    echo.
)

echo API查询示例:
echo   http://localhost:8080/leaderboard/buy?timeframe=15m
echo   http://localhost:8080/leaderboard/buy?timeframe=30m
echo   http://localhost:8080/leaderboard/buy?timeframe=1h
echo   http://localhost:8080/leaderboard/buy?timeframe=2h
echo   http://localhost:8080/leaderboard/buy?timeframe=4h
echo.

echo 📊 启动榜单API服务...
start "LeaderboardAPI" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & title LeaderboardAPI & python services\leaderboard_api.py --port 8080 & echo 榜单API服务已停止 & pause"

echo.
echo 🎯 所有服务已启动完成！
echo    窗口标题包含时间框架信息，便于识别
echo    每个时间框架的数据完全独立存储
echo.

:end
pause