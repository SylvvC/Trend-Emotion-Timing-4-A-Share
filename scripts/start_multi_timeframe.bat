@echo off
chcp 65001 >nul
call conda activate base
echo =====================================================
echo        TET Multi-Timeframe Parallel Startup Script
echo =====================================================
echo.
echo This script will start multiple TET services simultaneously
echo Each timeframe runs independently without interference
echo.

echo Choose startup mode:
echo [1] Quick mode - 15m + 1h dual timeframe
echo [2] Full mode - 15m + 30m + 1h triple timeframe
echo [3] All mode - 15m + 30m + 1h + 4h quad timeframe
echo [4] Custom mode
echo [5] Scanner-only mode (only fast_scanner)
echo [0] Exit
echo.

set /p choice="Please choose (0-5): "

if "%choice%"=="0" goto :end
if "%choice%"=="1" goto :quick
if "%choice%"=="2" goto :full
if "%choice%"=="3" goto :all
if "%choice%"=="4" goto :custom
if "%choice%"=="5" goto :scanner_only
goto :invalid

:quick
echo.
echo Starting quick mode: 15m + 1h dual timeframe
call :start_global_services
call :start_timeframe 15m
call :start_timeframe 1h
goto :finish

:full
echo.
echo Starting full mode: 15m + 30m + 1h triple timeframe
call :start_global_services
call :start_timeframe 15m
call :start_timeframe 30m
call :start_timeframe 1h
goto :finish

:all
echo.
echo Starting all mode: 15m + 30m + 1h + 2h + 4h + 1d full timeframe
call :start_global_services
call :start_timeframe 15m
call :start_timeframe 30m
call :start_timeframe 1h
call :start_timeframe 2h
call :start_timeframe 4h
call :start_timeframe 1d
goto :finish

:custom
echo.
echo Custom mode - Enter timeframes to start
echo Supported: 15m, 30m, 1h, 2h, 4h, 1d
echo Example: 15m 4h (separated by spaces)
echo.
set /p timeframes="Please enter timeframes: "
call :start_global_services
for %%i in (%timeframes%) do (
    call :start_timeframe %%i
)
goto :finish

:scanner_only
echo.
echo Scanner-only mode - Enter timeframes to scan
echo Supported: 15m, 30m, 1h, 2h, 4h, 1d
echo Example: 15m 1h (separated by spaces)
echo.
set /p timeframes="Please enter timeframes: "
for %%i in (%timeframes%) do (
    call :start_scanner_only_timeframe %%i
)
goto :finish

:start_timeframe
set tf=%1
echo.
echo Starting %tf% timeframe services...
echo.

echo 1. Data update service (%tf%)
start "TET-Data-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\real_time_data_updater.py --timeframe %tf% & pause"

timeout /t 2 /nobreak > nul

echo 2. Fast scanner service (%tf%) [enhanced indicators with TET logic]
start "TET-Scanner-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\fast_scanner.py --timeframe %tf% --enable-trading --enable-martingale --martingale-levels 2 --martingale-multiplier 1 & pause"

echo 3. Signal dashboard service (%tf%)
start "TET-Dashboard-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\signal_dashboard.py --timeframe %tf% & pause"

echo Success: %tf% timeframe services started
timeout /t 3 /nobreak > nul
goto :eof

:start_scanner_only_timeframe
set tf=%1
echo.
echo Starting scanner-only for %tf% timeframe...
echo.

echo Fast scanner service (%tf%) [no data updater, no dashboard, with TET logic]
start "TET-Scanner-%tf%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\fast_scanner.py --timeframe %tf% --enable-trading --enable-martingale --martingale-levels 2 --martingale-multiplier 1 & pause"

echo Success: %tf% timeframe scanner started
timeout /t 2 /nobreak > nul
goto :eof

:finish
echo.
echo =====================================================
echo        Multi-timeframe services startup complete!
echo =====================================================
echo.
echo Check taskbar for launched service windows
echo Each timeframe has independent data and signals
echo.
echo API query examples:
echo   http://localhost:8080/leaderboard/buy?timeframe=15m
echo   http://localhost:8080/leaderboard/buy?timeframe=1h
echo   http://localhost:8080/leaderboard/buy?timeframe=4h
echo.
goto :end

:start_global_services
echo.
echo Starting global enhanced data feeders (OI, Funding, LIQ, Orderbook)...
echo.
echo A. Open Interest (OI) updater (global)
start "TET-OI" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\oi_data_updater.py --timeframe 15m & pause"

timeout /t 2 /nobreak > nul

echo B. Funding Rate updater (global)
start "TET-FUNDING" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\funding_rate_updater.py --interval 600 --history-hours 72 --retention-hours 168 & pause"

timeout /t 2 /nobreak > nul

echo C. Liquidation WebSocket (global)
start "TET-LIQ" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\liquidation_websocket.py --retention-hours 24 & pause"

timeout /t 2 /nobreak > nul

echo D. Orderbook WebSocket (global)
start "TET-ORDERBOOK" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\orderbook_websocket.py --retention-hours 2 & pause"

timeout /t 2 /nobreak > nul

echo E. Volatility Monitor (global)
start "TET-VOLATILITY" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\volatility_monitor.py --interval 300 --top 15 & pause"

echo Global enhanced data feeders started
goto :eof

:invalid
echo.
echo Invalid choice, please restart the script
goto :end

:end
pause
