#!/usr/bin/env python3
"""
合约交易功能测试脚本
"""

import asyncio
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from futures_trader import FuturesTrader

async def test_trading_basic():
    """基础交易功能测试"""
    print("🧪 开始基础交易功能测试...")
    
    # 创建交易器实例（测试网模式，无API密钥）
    trader = FuturesTrader(
        api_key=None,  # 无API密钥的测试
        api_secret=None,
        leverage=20,
        position_size_usdt=200.0,
        testnet=True
    )
    
    # 测试基础功能
    print(f"✅ 交易器创建成功")
    print(f"   - 杠杆: {trader.leverage}x")
    print(f"   - 仓位大小: {trader.position_size_usdt} USDT")
    print(f"   - 测试网模式: {trader.testnet}")
    
    # 测试计算仓位大小
    test_prices = [50000, 2000, 100, 1.5]
    print(f"\n📊 仓位大小计算测试:")
    for price in test_prices:
        size = trader.calculate_position_size(price)
        margin = (size * price) / trader.leverage
        print(f"   价格 ${price:8.2f} -> 数量: {size:10.6f} -> 保证金: ${margin:6.2f}")
    
    # 测试持仓摘要
    summary = trader.get_positions_summary()
    print(f"\n📋 持仓摘要: {summary}")
    
    # 测试模拟信号处理（无实际交易）
    test_signal = {
        'signal_type': 'STRONG_BUY',
        'timing_value': 1.8,
        'confidence': 85.0,
        'price': 45000.0,
        'symbol': 'BTC/USDT'
    }
    
    print(f"\n🔄 模拟信号处理测试:")
    print(f"   信号: {test_signal}")
    print(f"   结果: 无API密钥，跳过实际交易")
    
    # 清理
    await trader.cleanup()
    print(f"\n✅ 基础测试完成")

async def test_with_api_keys():
    """带API密钥的测试（需要用户提供真实密钥）"""
    print("\n🔐 API密钥测试...")
    print("⚠️  这需要真实的API密钥，请确保使用测试网!")
    
    # 用户可以在这里输入测试密钥
    api_key = input("输入测试网API Key (留空跳过): ").strip()
    if not api_key:
        print("跳过API测试")
        return
    
    api_secret = input("输入测试网API Secret: ").strip()
    if not api_secret:
        print("跳过API测试")
        return
    
    trader = FuturesTrader(
        api_key=api_key,
        api_secret=api_secret,
        leverage=5,  # 较低杠杆用于测试
        position_size_usdt=10.0,  # 较小仓位用于测试
        testnet=True
    )
    
    try:
        # 测试交易所连接
        print("🔗 测试交易所连接...")
        success = await trader.initialize_exchange()
        
        if success:
            print("✅ 交易所连接成功")
            
            # 获取持仓摘要
            summary = trader.get_positions_summary()
            print(f"📋 当前持仓: {summary}")
            
            # 测试风险管理检查
            print("🛡️  测试风险管理...")
            await trader.check_risk_management()
            print("✅ 风险管理检查完成")
            
        else:
            print("❌ 交易所连接失败")
            
    except Exception as e:
        print(f"❌ 测试异常: {e}")
    finally:
        await trader.cleanup()

def main():
    """主测试函数"""
    print("🚀 TET 合约交易功能测试")
    print("=" * 50)
    
    try:
        # 运行基础测试
        asyncio.run(test_trading_basic())
        
        # 询问是否进行API测试
        response = input("\n是否进行API连接测试? (y/N): ").strip().lower()
        if response in ['y', 'yes']:
            asyncio.run(test_with_api_keys())
        
        print("\n🎉 所有测试完成!")
        
    except KeyboardInterrupt:
        print("\n⚠️  测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")

if __name__ == "__main__":
    main()