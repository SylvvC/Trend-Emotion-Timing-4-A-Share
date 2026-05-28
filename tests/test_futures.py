#!/usr/bin/env python3
"""
合约交易功能测试脚本
用于测试 FuturesTrader 类的各项功能
"""

import asyncio
import logging
import json
from datetime import datetime
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))
from core.order_executor import FuturesTrader

# 尝试从config导入API密钥和代理设置
try:
    from config import BN_API_KEY, BN_API_SECRET, HTTP_PROXY, HTTPS_PROXY
    DEFAULT_API_KEY = BN_API_KEY
    DEFAULT_API_SECRET = BN_API_SECRET

    # 设置环境变量代理
    os.environ['HTTP_PROXY'] = HTTP_PROXY
    os.environ['HTTPS_PROXY'] = HTTPS_PROXY
    os.environ['http_proxy'] = HTTP_PROXY
    os.environ['https_proxy'] = HTTPS_PROXY

    print("✅ 从config.py加载到API密钥和代理设置")
    print(f"🌐 代理设置: {HTTP_PROXY}")
except ImportError:
    DEFAULT_API_KEY = None
    DEFAULT_API_SECRET = None
    print("⚠️ 未找到config.py，请手动提供API密钥")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FuturesTraderTester:
    """合约交易测试类"""
    
    def __init__(self):
        self.trader = None
    
    async def test_network_connectivity(self):
        """测试1: 网络连接性"""
        print("\n" + "="*50)
        print("测试1: 网络连接性测试")
        print("="*50)

        if not self.trader:
            self.trader = FuturesTrader(testnet=False)  # 修复：使用实盘环境
        await self.trader.test_network_connectivity()
    
    async def test_api_connection(self, api_key: str, api_secret: str):
        """测试2: API连接测试"""
        print("\n" + "="*50)
        print("测试2: API连接测试")
        print("="*50)
        
        # ⚠️ 实盘测试 - 使用最小风险参数
        self.trader = FuturesTrader(
            api_key=api_key,
            api_secret=api_secret,
            testnet=False,  # 实盘环境
            leverage=1,     # 最低杠杆1倍
            position_size_usdt=5.0  # 最小仓位5U
        )
        
        success = await self.trader.initialize_exchange()
        
        if success:
            print("✅ API连接测试成功")
            
            # 显示账户信息
            positions = self.trader.get_positions_summary()
            print(f"当前持仓数量: {positions['total_positions']}")
            
            return True
        else:
            print("❌ API连接测试失败")
            return False
    
    async def test_mock_signal_processing(self):
        """测试3: 模拟信号处理"""
        print("\n" + "="*50)
        print("测试3: 模拟信号处理测试")
        print("="*50)

        if not self.trader or not self.trader.trading_enabled:
            print("❌ 交易器未初始化或未启用，跳过信号测试")
            return

        # ⚠️ 实盘交易安全确认
        print("\n" + "⚠️" * 20)
        print("🚨 实盘交易风险警告 🚨")
        print("⚠️" * 20)
        print("本测试将在币安实盘环境进行真实交易！")
        print("参数设置：")
        print(f"  - 杠杆: {self.trader.leverage}倍")
        print(f"  - 仓位: {self.trader.position_size_usdt} USDT")
        print(f"  - 最大持仓: {self.trader.max_positions} 个")
        print(f"  - 止损: {self.trader.stop_loss_pct*100:.1f}%")
        print(f"  - 止盈: {self.trader.take_profit_pct*100:.1f}%")
        print("\n是否确认进行实盘测试？(输入 'YES' 继续，其他任意键取消)")

        try:
            user_input = input("请输入: ").strip()
            if user_input != 'YES':
                print("❌ 用户取消测试，跳过信号处理")
                return
        except:
            print("❌ 无法获取用户输入，跳过信号处理")
            return

        print("✅ 用户确认，开始实盘测试（最小风险）")
        
        # ⚠️ 实盘测试信号 - 使用当前市场价格避免偏差
        print("📊 获取当前市场价格...")
        try:
            btc_ticker = await self.trader.exchange.fetch_ticker("BTC/USDT")
            current_btc_price = btc_ticker['last']
            print(f"   BTC当前价格: {current_btc_price}")
        except:
            current_btc_price = 0  # 价格检查会处理

        mock_signals = [
            {
                "symbol": "BTC/USDT",
                "signal_type": "STRONG_BUY",
                "timing_indicator": 1.8,
                "confidence": 85.0,
                "price": current_btc_price,  # 使用当前市场价格
                "explanation": "⚠️ 实盘测试信号：BTC 5U仓位",
                "calculated_at": datetime.now().isoformat()
            },
            {
                "symbol": "ETH/USDT",
                "signal_type": "HOLD",  # 改为HOLD，避免开仓
                "timing_indicator": 0.5,
                "confidence": 60.0,
                "price": 0,  # HOLD信号不需要价格
                "explanation": "测试信号：持有（不开仓）",
                "calculated_at": datetime.now().isoformat()
            }
        ]
        
        print(f"处理 {len(mock_signals)} 个模拟信号...")
        
        results = []
        for signal in mock_signals:
            print(f"\n处理信号: {signal['symbol']} - {signal['signal_type']}")
            
            try:
                success = await self.trader.handle_trading_signal(
                    signal['symbol'], 
                    signal
                )
                
                result = {
                    'symbol': signal['symbol'],
                    'signal_type': signal['signal_type'],
                    'success': success,
                    'timestamp': datetime.now().isoformat()
                }
                results.append(result)
                
                if success:
                    print(f"✅ {signal['symbol']}: 信号处理成功")
                else:
                    print(f"⚠️ {signal['symbol']}: 信号处理失败或跳过")
                    
            except Exception as e:
                print(f"❌ {signal['symbol']}: 处理异常 - {e}")
                results.append({
                    'symbol': signal['symbol'],
                    'success': False,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                })
        
        print(f"\n信号处理结果摘要:")
        successful = len([r for r in results if r.get('success')])
        print(f"成功: {successful}/{len(results)}")
        
        return results
    
    async def test_position_management(self):
        """测试4: 持仓管理"""
        print("\n" + "="*50)
        print("测试4: 持仓管理测试")
        print("="*50)
        
        if not self.trader or not self.trader.trading_enabled:
            print("❌ 交易器未启用，跳过持仓管理测试")
            return
        
        # 显示当前持仓
        positions = self.trader.get_positions_summary()
        print(f"当前持仓摘要:")
        print(f"- 持仓数量: {positions['total_positions']}")
        print(f"- 持仓币种: {positions['symbols']}")
        
        if positions['total_positions'] > 0:
            print("\n持仓详情:")
            for symbol, details in positions.get('details', {}).items():
                print(f"  {symbol}:")
                print(f"    方向: {details.get('side', 'N/A')}")
                print(f"    数量: {details.get('size', 'N/A')}")
                print(f"    入场价: {details.get('entry_price', 'N/A')}")
                print(f"    杠杆: {details.get('leverage', 'N/A')}x")
        
        # 测试风险管理
        print("\n执行风险管理检查...")
        try:
            await self.trader.check_risk_management()
            print("✅ 风险管理检查完成")
        except Exception as e:
            print(f"❌ 风险管理检查失败: {e}")
    
    async def test_manual_close_positions(self):
        """测试5: 手动平仓测试"""
        print("\n" + "="*50)
        print("测试5: 手动平仓测试")
        print("="*50)
        
        if not self.trader or not self.trader.trading_enabled:
            print("❌ 交易器未启用，跳过平仓测试")
            return
        
        positions = self.trader.get_positions_summary()
        
        if positions['total_positions'] == 0:
            print("ℹ️ 当前无持仓，跳过平仓测试")
            return
        
        print(f"发现 {positions['total_positions']} 个持仓，准备手动平仓...")
        
        for symbol in positions['symbols']:
            try:
                print(f"\n尝试平仓: {symbol}")
                success = await self.trader.close_position(symbol, "测试手动平仓")
                
                if success:
                    print(f"✅ {symbol}: 平仓成功")
                else:
                    print(f"❌ {symbol}: 平仓失败")
                    
            except Exception as e:
                print(f"❌ {symbol}: 平仓异常 - {e}")
    
    async def cleanup(self):
        """清理资源"""
        if self.trader:
            await self.trader.cleanup()

async def run_full_test(api_key: str = None, api_secret: str = None):
    """运行完整测试套件"""
    tester = FuturesTraderTester()

    # 使用提供的密钥或默认密钥
    test_api_key = api_key or DEFAULT_API_KEY
    test_api_secret = api_secret or DEFAULT_API_SECRET

    try:
        print("🚀 开始合约交易功能测试")
        print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        if test_api_key and test_api_secret:
            print(f"📋 使用API密钥: {test_api_key[:8]}...{test_api_key[-4:]}")
        else:
            print("⚠️ 未提供API密钥")

        # 测试1: 网络连接
        await tester.test_network_connectivity()

        # 如果有API密钥，进行完整测试
        if test_api_key and test_api_secret:
            # 测试2: API连接
            api_success = await tester.test_api_connection(test_api_key, test_api_secret)
            
            if api_success:
                # 测试3: 信号处理
                await tester.test_mock_signal_processing()
                
                # 测试4: 持仓管理
                await tester.test_position_management()
                
                # 测试5: 手动平仓（可选）
                print("\n是否要执行手动平仓测试？(这会关闭所有测试持仓)")
                print("输入 'yes' 确认，其他任意键跳过:")
                # 注意：在实际使用中，这里可以添加用户输入确认
                # user_input = input().strip().lower()
                # if user_input == 'yes':
                #     await tester.test_manual_close_positions()
                
        else:
            print("\n⚠️ 未提供API密钥，仅进行网络连接测试")
            print("要进行完整测试，请提供 --api-key 和 --api-secret 参数")
        
        print("\n" + "="*50)
        print("🎉 测试完成")
        print("="*50)
        
    except Exception as e:
        print(f"\n❌ 测试过程中发生异常: {e}")
        
    finally:
        await tester.cleanup()

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='合约交易功能测试')
    parser.add_argument('--api-key', type=str, help='Binance API Key (测试网)')
    parser.add_argument('--api-secret', type=str, help='Binance API Secret (测试网)')
    parser.add_argument('--no-default', action='store_true', help='不使用config.py中的默认密钥')

    args = parser.parse_args()

    print("=" * 60)
    print("           合约交易功能测试脚本")
    print("=" * 60)
    print("🚨 警告：此脚本使用Binance实盘环境进行测试")
    print("🚨 将会使用真实资金进行交易")
    print("🚨 已设置最小风险参数（1倍杠杆，5U仓位）")
    print("=" * 60)

    # 检查API密钥配置
    if args.api_key and args.api_secret:
        print("📋 使用命令行提供的API密钥")
    elif not args.no_default and DEFAULT_API_KEY and DEFAULT_API_SECRET:
        print("📋 使用config.py中的默认API密钥")
    else:
        print("⚠️ 未提供API密钥，将仅进行网络连接测试")

    print("=" * 60)

    # 运行测试
    use_api_key = None if args.no_default else args.api_key
    use_api_secret = None if args.no_default else args.api_secret
    asyncio.run(run_full_test(use_api_key, use_api_secret))

if __name__ == "__main__":
    main()