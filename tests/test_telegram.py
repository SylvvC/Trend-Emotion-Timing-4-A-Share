#!/usr/bin/env python3
"""
Telegram告警测试脚本
用于验证Telegram Bot配置是否正确
"""

import sys
import os
import time
import requests

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from real_time_signals import Telegram

def test_telegram_connection():
    """测试Telegram连接"""
    print("🚀 开始测试Telegram连接...")
    
    # 配置信息
    bot_token = "8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M"
    chat_id = "-4820667365"
    
    print(f"Bot Token: {bot_token[:20]}...")
    print(f"Chat ID: {chat_id}")
    print()
    
    # 测试1: 直接API调用
    print("📡 测试1: 直接API调用")
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data['ok']:
                bot_info = data['result']
                print(f"✅ Bot信息获取成功:")
                print(f"   名称: {bot_info.get('first_name', 'N/A')}")
                print(f"   用户名: @{bot_info.get('username', 'N/A')}")
                print(f"   ID: {bot_info.get('id', 'N/A')}")
            else:
                print(f"❌ API返回错误: {data}")
                return False
        else:
            print(f"❌ HTTP错误: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False
    
    print()
    
    # 测试2: 发送简单消息
    print("📤 测试2: 发送简单消息")
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": "🧪 Telegram连接测试\n\n这是一条来自TET交易信号系统的测试消息。",
            "parse_mode": "Markdown"
        }
        
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data['ok']:
                print("✅ 简单消息发送成功")
            else:
                print(f"❌ 消息发送失败: {data}")
                return False
        else:
            print(f"❌ HTTP错误: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ 发送失败: {e}")
        return False
    
    print()
    
    # 测试3: 使用自定义Telegram类（新格式）
    print("📤 测试3: 使用自定义Telegram类（新格式）")
    try:
        tg = Telegram(bot_token, chat_id)
        
        title = "🔔 邪修MACD信号 - TEST/USDT"
        test_lines = [
            "## 🚀 **STRONG_BUY**",
            "**交易对:** TEST/USDT",
            "**价格:** $1234.5678",
            "**指标:** 1.750",
            "**置信度:** 95.0%",
            "**时间:** 18:30:00"
        ]
        
        tg.send(title, test_lines, cooldown=0)  # 跳过冷却时间
        print("✅ 新格式消息发送完成")
        
    except Exception as e:
        print(f"❌ 自定义类发送失败: {e}")
        return False
    
    print()
    print("🎉 所有测试完成!")
    return True

def test_chat_permissions():
    """测试聊天权限"""
    print("🔐 测试聊天权限...")
    
    bot_token = "8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M"
    chat_id = "-4820667365"
    
    try:
        url = f"https://api.telegram.org/bot{bot_token}/getChat"
        payload = {"chat_id": chat_id}
        
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data['ok']:
                chat_info = data['result']
                print(f"✅ 聊天信息:")
                print(f"   类型: {chat_info.get('type', 'N/A')}")
                print(f"   标题: {chat_info.get('title', 'N/A')}")
                print(f"   ID: {chat_info.get('id', 'N/A')}")
                
                # 检查Bot权限
                try:
                    member_url = f"https://api.telegram.org/bot{bot_token}/getChatMember"
                    bot_info_response = requests.get(f"https://api.telegram.org/bot{bot_token}/getMe")
                    if bot_info_response.json()['ok']:
                        bot_id = bot_info_response.json()['result']['id']
                        
                        member_payload = {"chat_id": chat_id, "user_id": bot_id}
                        member_response = requests.post(member_url, json=member_payload, timeout=10)
                        
                        if member_response.json()['ok']:
                            member_info = member_response.json()['result']
                            print(f"   Bot状态: {member_info.get('status', 'N/A')}")
                        
                except Exception as e:
                    print(f"   权限检查失败: {e}")
                    
            else:
                print(f"❌ 获取聊天信息失败: {data}")
        else:
            print(f"❌ HTTP错误: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 权限检查失败: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 TET Telegram告警测试")
    print("=" * 60)
    print()
    
    # 测试连接
    success = test_telegram_connection()
    
    print()
    print("=" * 60)
    
    # 测试权限
    test_chat_permissions()
    
    print()
    print("=" * 60)
    
    if success:
        print("🎉 测试完成: Telegram配置正确!")
        print("💡 如果没有收到消息，请检查:")
        print("   1. Bot是否已添加到群组")
        print("   2. 群组Chat ID是否正确")
        print("   3. Bot是否有发送消息权限")
    else:
        print("❌ 测试失败: 请检查配置!")
        
    print("=" * 60)