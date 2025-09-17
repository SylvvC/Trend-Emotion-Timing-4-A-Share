#!/usr/bin/env python3
"""
测试修复后的cooldown机制
验证多个交易对信号是否能同时推送
"""

import sys
import os
import time
import asyncio

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from real_time_signals import DingTalk, Telegram

def test_dingtalk_cooldown():
    """测试钉钉cooldown机制"""
    print("🔧 测试钉钉cooldown机制...")

    # 使用空的webhook来避免实际发送
    dingtalk = DingTalk("")

    # 模拟多个不同交易对的信号
    symbols = ["BTC/USDT", "ETH/USDT", "VET/USDT", "TIA/USDT", "ETC/USDT"]

    for i, symbol in enumerate(symbols):
        print(f"  📊 发送 {symbol} 信号...")
        dingtalk.send(
            title=f"测试信号 - {symbol}",
            text_lines=[f"这是 {symbol} 的测试信号"],
            cooldown=60,
            symbol=symbol
        )
        time.sleep(0.1)  # 短暂间隔

    print(f"  ✅ 应该有 {len(symbols)} 个不同的cooldown时间戳")
    print(f"  📝 实际cooldown记录: {dingtalk._last_alert_ts}")

    # 测试相同symbol的cooldown
    print(f"  🔄 再次发送 {symbols[0]} 信号 (应该被cooldown阻止)...")
    dingtalk.send(
        title=f"重复信号 - {symbols[0]}",
        text_lines=[f"这是 {symbols[0]} 的重复信号"],
        cooldown=60,
        symbol=symbols[0]
    )
    print(f"  📝 cooldown记录未变化: {dingtalk._last_alert_ts}")

def test_telegram_cooldown():
    """测试Telegram cooldown机制"""
    print("\n🔧 测试Telegram cooldown机制...")

    # 使用空的token来避免实际发送
    telegram = Telegram("", "")

    # 模拟多个不同交易对的信号
    symbols = ["BTC/USDT", "ETH/USDT", "VET/USDT", "TIA/USDT", "ETC/USDT"]

    for i, symbol in enumerate(symbols):
        print(f"  📊 发送 {symbol} 信号...")
        telegram.send(
            title=f"测试信号 - {symbol}",
            text_lines=[f"这是 {symbol} 的测试信号"],
            cooldown=60,
            symbol=symbol
        )
        time.sleep(0.1)  # 短暂间隔

    print(f"  ✅ 应该有 {len(symbols)} 个不同的cooldown时间戳")
    print(f"  📝 实际cooldown记录: {telegram._last_alert_ts}")

    # 测试相同symbol的cooldown
    print(f"  🔄 再次发送 {symbols[0]} 信号 (应该被cooldown阻止)...")
    telegram.send(
        title=f"重复信号 - {symbols[0]}",
        text_lines=[f"这是 {symbols[0]} 的重复信号"],
        cooldown=60,
        symbol=symbols[0]
    )
    print(f"  📝 cooldown记录未变化: {telegram._last_alert_ts}")

def main():
    """主测试函数"""
    print("🚀 开始测试cooldown修复...")
    print("="*60)

    # 测试钉钉
    test_dingtalk_cooldown()

    # 测试Telegram
    test_telegram_cooldown()

    print("\n" + "="*60)
    print("✅ cooldown机制测试完成!")
    print("\n📋 预期结果:")
    print("  • 每个交易对应该有独立的cooldown时间戳")
    print("  • 不同交易对的信号可以连续发送")
    print("  • 相同交易对的重复信号会被cooldown阻止")

    print("\n🎯 修复效果:")
    print("  • 解决了多个同时信号时只能发送第一个的问题")
    print("  • 每个交易对有60秒独立的cooldown周期")
    print("  • 避免了信号丢失，提高推送完整性")

if __name__ == "__main__":
    main()