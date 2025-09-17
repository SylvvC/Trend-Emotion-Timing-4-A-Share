#!/usr/bin/env python3
"""
启动脚本 - TET实时信号监控
"""

import sys
import os
import argparse
import asyncio

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from real_time_signals import RealTimeSignalMonitor
from signal_config import *

def main():
    parser = argparse.ArgumentParser(description='TET实时买卖信号监控')
    parser.add_argument('--symbols', choices=['default', 'defi', 'layer1'], 
                       default='default', help='选择监控的币种组合')
    parser.add_argument('--timeframe', default='15m', 
                       choices=['5m', '15m', '30m', '1h', '4h'],
                       help='K线时间框架')
    parser.add_argument('--days', type=int, default=30,
                       help='历史数据回看天数')
    parser.add_argument('--interval', type=int, default=60,
                       help='扫描间隔(秒)')
    parser.add_argument('--dingtalk-webhook', type=str, default='https://oapi.dingtalk.com/robot/send?access_token=68013d418c0cc183e180208be28f45746f88f41844f6b84fd1e558c1d95b665f',
                       help='钉钉机器人Webhook URL')
    parser.add_argument('--dingtalk-secret', type=str, default='SEC94bb15b69f4c9a45f2d57fa639d46d5eedd77cb6f7b7faa3790c712a7ad666de',
                       help='钉钉机器人Secret密钥')
    # default="8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M",
    parser.add_argument('--telegram-token', type=str, default="8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M",
                       help='Telegram机器人Token')
    # default="-4820667365",
    parser.add_argument('--telegram-chat-id', type=str, default="-1003072170844",
                       help='Telegram聊天ID:516247713')
    
    args = parser.parse_args()
    
    # Select symbol group
    if args.symbols == 'defi':
        symbols = DEFI_SYMBOLS
        group_name = "DeFi币种"
    elif args.symbols == 'layer1':
        symbols = LAYER1_SYMBOLS  
        group_name = "Layer1币种"
    else:
        symbols = DEFAULT_SYMBOLS
        group_name = "主流币种"
    
    print(f"🚀 启动TET实时信号监控")
    print(f"📊 监控组合: {group_name}")
    print(f"💰 币种数量: {len(symbols)}")
    print(f"⏰ 时间框架: {args.timeframe}")
    print(f"📅 历史数据: {args.days}天") 
    print(f"🔄 扫描间隔: {args.interval}秒")
    print(f"📝 日志文件: tet_signals.log")
    print(f"💾 历史存储: signal_history.json")
    
    # 告警通道状态
    alert_channels = []
    if args.dingtalk_webhook:
        dingtalk_status = "钉钉告警: 已启用"
        if args.dingtalk_secret:
            dingtalk_status += " (加签验证)"
        alert_channels.append(dingtalk_status)
    
    if args.telegram_token and args.telegram_chat_id:
        alert_channels.append("Telegram告警: 已启用")
    
    if alert_channels:
        print(f"📲 告警通道: {' | '.join(alert_channels)}")
    else:
        print(f"📲 告警通道: 未配置 (仅控制台输出)")
    
    print("\n按 Ctrl+C 停止监控\n")
    
    # Create and run monitor
    monitor = RealTimeSignalMonitor(
        symbols=symbols,
        timeframe=args.timeframe,
        lookback_days=args.days,
        dingtalk_webhook=args.dingtalk_webhook,
        dingtalk_secret=args.dingtalk_secret,
        telegram_bot_token=args.telegram_token,
        telegram_chat_id=args.telegram_chat_id
    )
    
    # Override scan interval
    monitor.scan_interval = args.interval
    
    try:
        asyncio.run(monitor.monitor_symbols())
    except KeyboardInterrupt:
        print("\n✅ 监控已停止")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())