#!/usr/bin/env python3
"""
Telegram网络连接测试脚本
"""

import requests
import sys
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import urllib3

def test_telegram_connection():
    """测试Telegram连接"""
    bot_token = "8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M"
    chat_id = "-4820667365"
    
    print("🌐 Telegram网络连接测试")
    print("=" * 50)
    
    # 测试1: 基本连通性
    print("1. 测试Telegram API连通性...")
    try:
        test_url = "https://api.telegram.org"
        resp = requests.get(test_url, timeout=10)
        print(f"   ✅ 基本连接正常: {resp.status_code}")
    except Exception as e:
        print(f"   ❌ 基本连接失败: {e}")
        return False
    
    # 测试2: Bot API
    print("\n2. 测试Bot API...")
    try:
        bot_url = f"https://api.telegram.org/bot{bot_token}/getMe"
        resp = requests.get(bot_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data['ok']:
                print(f"   ✅ Bot验证成功: {data['result']['username']}")
            else:
                print(f"   ❌ Bot验证失败: {data}")
        else:
            print(f"   ❌ HTTP错误: {resp.status_code}")
    except Exception as e:
        print(f"   ❌ Bot API测试失败: {e}")
    
    # 测试3: 增强连接方式
    print("\n3. 测试增强连接方式...")
    
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    retry_strategy = Retry(
        total=2,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["POST"]
    )
    
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    
    test_payload = {
        "chat_id": chat_id,
        "text": "🧪 网络连接测试消息",
        "disable_web_page_preview": True
    }
    
    send_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    configs = [
        {"name": "正常SSL", "verify": True, "timeout": 15},
        {"name": "禁用SSL验证", "verify": False, "timeout": 15},
        {"name": "延长超时", "verify": True, "timeout": 30},
    ]
    
    for config in configs:
        try:
            print(f"   尝试 {config['name']}...")
            config_copy = config.copy()
            name = config_copy.pop('name')
            
            resp = session.post(send_url, json=test_payload, **config_copy)
            
            if resp.status_code == 200:
                data = resp.json()
                if data['ok']:
                    print(f"   ✅ {name} 成功发送测试消息")
                    return True
                else:
                    print(f"   ❌ {name} API错误: {data}")
            else:
                print(f"   ❌ {name} HTTP错误: {resp.status_code}")
                
        except Exception as e:
            print(f"   ❌ {name} 连接错误: {str(e)[:100]}...")
    
    # 测试4: 代理检测
    print("\n4. 网络环境检测...")
    try:
        import os
        http_proxy = os.environ.get('HTTP_PROXY') or os.environ.get('http_proxy')
        https_proxy = os.environ.get('HTTPS_PROXY') or os.environ.get('https_proxy')
        
        if http_proxy or https_proxy:
            print(f"   📡 检测到代理设置:")
            if http_proxy:
                print(f"      HTTP_PROXY: {http_proxy}")
            if https_proxy:
                print(f"      HTTPS_PROXY: {https_proxy}")
        else:
            print("   📡 未检测到代理设置")
            
    except Exception as e:
        print(f"   ❌ 代理检测失败: {e}")
    
    print("\n💡 故障排除建议:")
    print("   1. 检查网络连接")
    print("   2. 尝试使用代理或VPN")
    print("   3. 检查防火墙设置")
    print("   4. 验证Bot Token是否正确")
    print("   5. 确认Chat ID是否有效")
    
    return False

if __name__ == "__main__":
    success = test_telegram_connection()
    
    if success:
        print("\n🎉 Telegram连接测试通过!")
    else:
        print("\n⚠️  Telegram连接存在问题，请检查网络配置")
    
    sys.exit(0 if success else 1)