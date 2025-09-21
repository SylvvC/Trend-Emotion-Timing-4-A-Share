#!/usr/bin/env python3
"""
简化的API测试脚本 - 直接使用aiohttp测试API连接
"""

import asyncio
import aiohttp
import json
import hmac
import hashlib
import time
import os
import sys

# 添加路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

try:
    from config import BN_API_KEY, BN_API_SECRET, HTTP_PROXY
    print(f"✅ 加载API密钥: {BN_API_KEY[:8]}...{BN_API_KEY[-4:]}")
    print(f"✅ 代理设置: {HTTP_PROXY}")
except ImportError:
    print("❌ 无法加载config.py")
    exit(1)

def create_signature(query_string, secret):
    """创建签名"""
    return hmac.new(
        secret.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

async def test_direct_api():
    """直接测试币安API"""
    print("🔍 开始直接API测试...")

    # 配置连接器
    connector = aiohttp.TCPConnector(ssl=False)
    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        trust_env=True
    ) as session:

        # 测试1: 公开API - 服务器时间
        print("\n=== 测试1: 服务器时间（公开API）===")
        try:
            url = "https://fapi.binance.com/fapi/v1/time"
            async with session.get(url, proxy=HTTP_PROXY) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ 服务器时间: {data}")
                else:
                    print(f"❌ 状态码: {response.status}")
        except Exception as e:
            print(f"❌ 公开API失败: {e}")

        # 测试2: 私有API - 账户信息
        print("\n=== 测试2: 账户信息（私有API）===")
        try:
            timestamp = int(time.time() * 1000)
            query_string = f"timestamp={timestamp}&recvWindow=10000"
            signature = create_signature(query_string, BN_API_SECRET)

            url = f"https://fapi.binance.com/fapi/v1/account?{query_string}&signature={signature}"

            headers = {
                'X-MBX-APIKEY': BN_API_KEY
            }

            async with session.get(url, headers=headers, proxy=HTTP_PROXY) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ 账户信息获取成功")

                    # 查找USDT余额
                    usdt_balance = 0
                    if 'assets' in data:
                        for asset in data['assets']:
                            if asset.get('asset') == 'USDT':
                                usdt_balance = float(asset.get('walletBalance', 0))
                                break
                    print(f"💰 USDT余额: {usdt_balance}")

                elif response.status == 401:
                    print("❌ API密钥认证失败")
                    text = await response.text()
                    print(f"错误信息: {text}")
                elif response.status == 403:
                    print("❌ API权限不足或IP限制")
                    text = await response.text()
                    print(f"错误信息: {text}")
                else:
                    print(f"❌ 状态码: {response.status}")
                    text = await response.text()
                    print(f"错误信息: {text}")

        except Exception as e:
            print(f"❌ 私有API失败: {e}")

        # 测试3: 不使用代理
        print("\n=== 测试3: 不使用代理 ===")
        try:
            url = "https://fapi.binance.com/fapi/v1/time"
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f"✅ 无代理连接成功: {data}")
                else:
                    print(f"❌ 无代理状态码: {response.status}")
        except Exception as e:
            print(f"❌ 无代理连接失败: {e}")

async def test_spot_vs_futures():
    """测试现货API vs 合约API"""
    print("\n🔄 测试现货API vs 合约API...")

    connector = aiohttp.TCPConnector(ssl=False)
    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
        trust_env=True
    ) as session:

        # 现货API
        print("\n=== 现货API测试 ===")
        try:
            timestamp = int(time.time() * 1000)
            query_string = f"timestamp={timestamp}&recvWindow=10000"
            signature = create_signature(query_string, BN_API_SECRET)

            url = f"https://api.binance.com/api/v3/account?{query_string}&signature={signature}"

            headers = {
                'X-MBX-APIKEY': BN_API_KEY
            }

            async with session.get(url, headers=headers, proxy=HTTP_PROXY) as response:
                print(f"现货API状态码: {response.status}")
                if response.status == 200:
                    print("✅ 现货API连接正常")
                else:
                    text = await response.text()
                    print(f"现货API错误: {text}")

        except Exception as e:
            print(f"❌ 现货API失败: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("           直接API连接测试")
    print("=" * 60)

    asyncio.run(test_direct_api())
    asyncio.run(test_spot_vs_futures())

    print("\n" + "=" * 60)
    print("测试完成")
    print("=" * 60)