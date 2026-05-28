#!/usr/bin/env python3
"""
测试真实Telegram消息格式的脚本
"""

import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from real_time_signals import Telegram

def test_real_message_format():
    """测试真实的消息格式"""
    
    print("🧪 测试真实Telegram消息格式")
    print("=" * 50)
    
    # 从环境变量读取配置（在.env中设置）
    import os
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    chat_id = os.getenv('TELEGRAM_CHAT_ID', '')
    
    # 创建Telegram实例
    tg = Telegram(bot_token, chat_id)
    
    # 模拟真实的告警消息格式
    test_cases = [
        {
            "name": "STRONG_BUY信号",
            "title": "🔔 TET信号 - 300750 宁德时代",
            "text_lines": [
                "## 🚀 **STRONG_BUY**",
                "**股票代码:** 300750",
                "**价格:** ¥182.35",
                "**指标:** 1.750",
                "**置信度:** 95.0%",
                "**时间:** 14:30:00"
            ]
        },
        {
            "name": "STRONG_SELL信号",
            "title": "🔔 TET信号 - 300274 阳光电源",
            "text_lines": [
                "## 🔻 **STRONG_SELL**",
                "**股票代码:** 300274",
                "**价格:** ¥54.68",
                "**指标:** -1.820",
                "**置信度:** 91.0%",
                "**时间:** 14:32:10"
            ]
        },
        {
            "name": "简化消息",
            "title": "TET信号 - 300750 宁德时代",
            "text_lines": [
                "STRONG_BUY",
                "股票代码: 300750",
                "价格: ¥231.45",
                "指标: 1.650",
                "置信度: 88.5%",
                "时间: 20:35:51"
            ]
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. 测试 {test_case['name']}:")
        
        try:
            # 发送消息（跳过冷却时间）
            tg.send(test_case['title'], test_case['text_lines'], cooldown=0)
            print(f"   ✅ 发送成功")
            
            # 等待一下再发送下一个
            import time
            time.sleep(2)
            
        except Exception as e:
            print(f"   ❌ 发送失败: {e}")
    
    print(f"\n🎉 测试完成!")

if __name__ == "__main__":
    test_real_message_format()