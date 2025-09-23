@echo off
chcp 65001 >nul
call conda activate base
echo =====================================================
echo        TET多时间框架并行启动脚本
echo =====================================================
echo.
echo 此脚本将同时启动多个时间框架的TET服务
echo 每个时间框架独立运行，不会互相干扰
echo.

echo 选择启动模式:
echo [1] 快速模式 - 15m + 1h 双周期
echo [2] 完整模式 - 15m + 1h + 4h 三周期
echo [3] 全量模式 - 15m + 1h + 4h + 1d 四周期
echo [4] 自定义模式
echo [0] 退出
echo.

set /p choice="请选择 (0-4): "

if "%choice%"=="0" goto :end
if "%choice%"=="1" goto :quick
if "%choice%"=="2" goto :full
if "%choice%"=="3" goto :all
if "%choice%"=="4" goto :custom
goto :invalid

:quick
echo.
echo 启动快速模式: 15m + 1h 双周期
call :start_timeframe 15m
call :start_timeframe 1h
goto :finish

:full
echo.
echo 启动完整模式: 15m + 1h + 4h 三周期
call :start_timeframe 15m
call :start_timeframe 1h
call :start_timeframe 4h
goto :finish

:all
echo.
echo 启动全量模式: 15m + 1h + 4h + 1d 四周期
call :start_timeframe 15m
call :start_timeframe 1h
call :start_timeframe 4h
call :start_timeframe 1d
goto :finish

:custom
echo.
echo 自定义模式 - 输入要启动的时间框架
echo 支持: 15m, 1h, 4h, 1d
echo 示例: 15m 4h (用空格分隔)
echo.
set /p timeframes="请输入时间框架: "
for %%i in (%timeframes%) do (
    call :start_timeframe %%i
)
goto :finish

:start_timeframe
set tf=%1
echo.
echo 启动 %tf% 时间框架服务...
echo.

echo 1. 数据更新服务 (%tf%)
start "TET-Data-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\real_time_data_updater.py --timeframe %tf% & pause"

timeout /t 2 /nobreak > nul

echo 2. 快速扫描服务 (%tf%)
start "TET-Scanner-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\fast_scanner.py --timeframe %tf% & pause"

echo 3. 信号面板服务 (%tf%)
start "TET-Dashboard-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\signal_dashboard.py --timeframe %tf% & pause"

echo ✅ %tf% 时间框架服务已启动
timeout /t 3 /nobreak > nul
goto :eof

:finish
echo.
echo =====================================================
echo             多时间框架服务启动完成！
echo =====================================================
echo.
echo 已启动的服务窗口请查看任务栏
echo 每个时间框架都有独立的数据和信号
echo.
echo API查询示例:
echo   http://localhost:8080/leaderboard/buy?timeframe=15m
echo   http://localhost:8080/leaderboard/buy?timeframe=1h
echo   http://localhost:8080/leaderboard/buy?timeframe=4h
echo.
goto :end

:invalid
echo.
echo ❌ 无效选择，请重新运行脚本
goto :end

:end
pause