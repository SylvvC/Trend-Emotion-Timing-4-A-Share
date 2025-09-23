@echo off
chcp 65001 >nul
call conda activate base
setlocal enabledelayedexpansion

:: 设置默认时间框架，可通过环境变量覆盖
if "%TET_TIMEFRAME%"=="" set TET_TIMEFRAME=15m

echo =====================================================
echo           启动TET单时间框架监控服务
echo =====================================================
echo.
echo 当前时间框架: %TET_TIMEFRAME%
echo.
echo 💡 多时间框架监控选项:
echo    - start_selective_monitoring.bat   (推荐: 选择性启动)
echo    - start_multi_timeframe_monitoring.bat (全量启动)
echo.
echo 📋 单时间框架设置:
echo    设置环境变量 TET_TIMEFRAME 可更改时间框架
echo    支持的时间框架: 15m, 30m, 1h, 2h, 4h, 1d
echo.

echo 1. 启动数据更新服务 (%TET_TIMEFRAME%)...
start "TET-DataUpdater-%TET_TIMEFRAME%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\real_time_data_updater.py --timeframe %TET_TIMEFRAME% & pause"

echo 2. 等待5秒让数据服务初始化...
timeout /t 5 /nobreak > nul

echo 3. 启动快速扫描服务 (%TET_TIMEFRAME%)...
start "TET-FastScanner-%TET_TIMEFRAME%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\fast_scanner.py --timeframe %TET_TIMEFRAME% & pause"

echo 4. 启动信号展示面板 (%TET_TIMEFRAME%)...
start "TET-Dashboard-%TET_TIMEFRAME%" cmd /c "chcp 65001 >nul & call conda activate base & cd /d D:\Project\trend_emotion_timing & python services\signal_dashboard.py --timeframe %TET_TIMEFRAME% & pause"

echo.
echo =====================================================
echo             所有服务已启动！(%TET_TIMEFRAME%)
echo =====================================================
echo 请查看新打开的窗口：
echo - TET-DataUpdater-%TET_TIMEFRAME%: 数据更新服务
echo - TET-FastScanner-%TET_TIMEFRAME%: 快速信号扫描
echo - TET-Dashboard-%TET_TIMEFRAME%: 实时信号面板
echo.
echo 更改时间框架方法:
echo   set TET_TIMEFRAME=1h ^& start_tet_services.bat
echo   set TET_TIMEFRAME=4h ^& start_tet_services.bat
echo.
pause