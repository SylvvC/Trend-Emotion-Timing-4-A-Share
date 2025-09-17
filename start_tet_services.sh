#!/bin/bash

# TET三服务架构启动脚本 - Linux/Mac版本
# 支持多时间框架

# 设置默认时间框架，可通过环境变量覆盖
TET_TIMEFRAME=${TET_TIMEFRAME:-15m}

echo "====================================================="
echo "         启动TET三服务架构 (多周期支持)"
echo "====================================================="
echo
echo "当前时间框架: $TET_TIMEFRAME"
echo "提示: 设置环境变量 TET_TIMEFRAME 可更改时间框架"
echo "      支持的时间框架: 15m, 1h, 4h, 1d"
echo

echo "1. 启动数据更新服务 ($TET_TIMEFRAME)..."
gnome-terminal --title="TET-DataUpdater-$TET_TIMEFRAME" -- bash -c "python3 real_time_data_updater.py --timeframe $TET_TIMEFRAME; exec bash" 2>/dev/null || \
xterm -title "TET-DataUpdater-$TET_TIMEFRAME" -e "python3 real_time_data_updater.py --timeframe $TET_TIMEFRAME; bash" 2>/dev/null || \
osascript -e "tell app \"Terminal\" to do script \"cd $(pwd) && python3 real_time_data_updater.py --timeframe $TET_TIMEFRAME\"" 2>/dev/null || \
nohup python3 real_time_data_updater.py --timeframe $TET_TIMEFRAME > data_updater_$TET_TIMEFRAME.log 2>&1 &

echo "2. 等待5秒让数据服务初始化..."
sleep 5

echo "3. 启动快速扫描服务 ($TET_TIMEFRAME)..."
gnome-terminal --title="TET-FastScanner-$TET_TIMEFRAME" -- bash -c "python3 fast_scanner.py --timeframe $TET_TIMEFRAME; exec bash" 2>/dev/null || \
xterm -title "TET-FastScanner-$TET_TIMEFRAME" -e "python3 fast_scanner.py --timeframe $TET_TIMEFRAME; bash" 2>/dev/null || \
osascript -e "tell app \"Terminal\" to do script \"cd $(pwd) && python3 fast_scanner.py --timeframe $TET_TIMEFRAME\"" 2>/dev/null || \
nohup python3 fast_scanner.py --timeframe $TET_TIMEFRAME > fast_scanner_$TET_TIMEFRAME.log 2>&1 &

echo "4. 启动信号展示面板 ($TET_TIMEFRAME)..."
gnome-terminal --title="TET-Dashboard-$TET_TIMEFRAME" -- bash -c "python3 signal_dashboard.py --timeframe $TET_TIMEFRAME; exec bash" 2>/dev/null || \
xterm -title "TET-Dashboard-$TET_TIMEFRAME" -e "python3 signal_dashboard.py --timeframe $TET_TIMEFRAME; bash" 2>/dev/null || \
osascript -e "tell app \"Terminal\" to do script \"cd $(pwd) && python3 signal_dashboard.py --timeframe $TET_TIMEFRAME\"" 2>/dev/null || \
nohup python3 signal_dashboard.py --timeframe $TET_TIMEFRAME > signal_dashboard_$TET_TIMEFRAME.log 2>&1 &

echo
echo "====================================================="
echo "           所有服务已启动！($TET_TIMEFRAME)"
echo "====================================================="
echo "请查看新打开的终端窗口或日志文件："
echo "- TET-DataUpdater-$TET_TIMEFRAME: 数据更新服务"
echo "- TET-FastScanner-$TET_TIMEFRAME: 快速信号扫描"
echo "- TET-Dashboard-$TET_TIMEFRAME: 实时信号面板"
echo
echo "更改时间框架方法:"
echo "  TET_TIMEFRAME=1h ./start_tet_services.sh"
echo "  TET_TIMEFRAME=4h ./start_tet_services.sh"
echo
echo "停止所有服务:"
echo "  pkill -f \"python3.*real_time_data_updater\""
echo "  pkill -f \"python3.*fast_scanner\""
echo "  pkill -f \"python3.*signal_dashboard\""