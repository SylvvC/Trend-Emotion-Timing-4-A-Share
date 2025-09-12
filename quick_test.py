"""
TET架构快速测试脚本
用于验证新架构的性能和功能
"""

import asyncio
import time
import logging
from background_data_updater import BackgroundDataUpdater
from fast_scanner import FastScanner
from signal_dashboard import SignalDashboard

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_data_updater():
    """测试数据更新服务"""
    print("🧪 测试后台数据更新服务...")
    
    async with BackgroundDataUpdater() as updater:
        # 测试单个符号数据拉取
        test_symbol = "BTC/USDT"
        success = await updater.fetch_and_store_data(test_symbol, force_full=True)
        
        if success:
            print(f"✅ {test_symbol} 数据拉取成功")
            
            # 验证数据完整性
            is_valid = await updater.validate_data_integrity(test_symbol)
            print(f"✅ 数据完整性检查: {'通过' if is_valid else '失败'}")
        else:
            print(f"❌ {test_symbol} 数据拉取失败")

async def test_fast_scanner():
    """测试快速扫描服务"""
    print("\n🧪 测试快速扫描服务...")
    
    async with FastScanner() as scanner:
        # 执行单次扫描
        start_time = time.time()
        result = await scanner.run_single_scan()
        elapsed = time.time() - start_time
        
        print(f"✅ 扫描完成:")
        print(f"   - 总符号数: {result['total_symbols']}")
        print(f"   - 成功数量: {result['successful_count']}")
        print(f"   - 失败数量: {result['failed_count']}")
        print(f"   - 扫描耗时: {elapsed:.1f}秒")
        print(f"   - 平均每符号: {elapsed/result['total_symbols']*1000:.0f}毫秒")
        
        # 显示前5个信号
        if result['signals']:
            print(f"\n📊 示例信号 (前5个):")
            for i, signal in enumerate(result['signals'][:5], 1):
                print(f"   {i}. {signal['symbol']}: {signal['signal_type']} "
                      f"(信号值: {signal['timing_indicator']:.3f})")

async def test_signal_dashboard():
    """测试信号面板"""
    print("\n🧪 测试信号展示面板...")
    
    async with SignalDashboard() as dashboard:
        # 加载信号数据
        signals = await dashboard.load_all_signals()
        
        if signals:
            print(f"✅ 加载到 {len(signals)} 个信号")
            
            # 显示排行榜
            buy_leaderboard = await dashboard.get_leaderboard("buy", 5)
            sell_leaderboard = await dashboard.get_leaderboard("sell", 5)
            
            if buy_leaderboard:
                print(f"\n🟢 买入信号排行榜 (Top 5) [>1.0]:")
                for i, (symbol, score) in enumerate(buy_leaderboard, 1):
                    print(f"   {i}. {symbol}: {score:.3f}")
            
            if sell_leaderboard:
                print(f"\n🔴 卖出信号排行榜 (Top 5) [<-1.0]:")
                for i, (symbol, score) in enumerate(sell_leaderboard, 1):
                    print(f"   {i}. {symbol}: {score:.3f}")
        else:
            print("❌ 未找到信号数据")

async def performance_comparison():
    """性能对比测试"""
    print("\n📈 性能对比测试...")
    
    # 测试新架构性能
    async with FastScanner() as scanner:
        print("🚀 新架构扫描测试 (从Redis缓存读取):")
        
        start_time = time.time()
        result = await scanner.run_single_scan()
        new_arch_time = time.time() - start_time
        
        print(f"   - 扫描时间: {new_arch_time:.1f}秒")
        print(f"   - 成功率: {result['successful_count']}/{result['total_symbols']} "
              f"({result['successful_count']/result['total_symbols']*100:.1f}%)")
    
    print(f"\n📊 性能提升分析:")
    old_arch_time = 150  # 假设原架构需要2.5分钟
    improvement = old_arch_time / new_arch_time
    
    print(f"   - 原架构预估时间: {old_arch_time}秒")
    print(f"   - 新架构实际时间: {new_arch_time:.1f}秒")
    print(f"   - 性能提升倍数: {improvement:.1f}x")
    print(f"   - 时间节省: {(1-new_arch_time/old_arch_time)*100:.1f}%")

async def main():
    """主测试函数"""
    print("🚀 TET新架构全面测试")
    print("=" * 50)
    
    try:
        # 1. 测试数据更新服务
        await test_data_updater()
        
        # 2. 测试快速扫描服务
        await test_fast_scanner()
        
        # 3. 测试信号面板
        await test_signal_dashboard()
        
        # 4. 性能对比
        await performance_comparison()
        
        print("\n" + "=" * 50)
        print("✅ 所有测试完成！")
        print("\n💡 使用建议:")
        print("   1. 运行 start_tet_services.bat 启动所有服务")
        print("   2. 或者分别运行:")
        print("      - python background_data_updater.py")
        print("      - python fast_scanner.py --once  (单次扫描)")
        print("      - python signal_dashboard.py")
        
    except Exception as e:
        logger.error(f"测试过程出错: {e}")
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    asyncio.run(main())
import numpy as np
import sys
import os
import warnings

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

try:
    from technical_indicators import TechnicalIndicators
    print("✅ 成功导入 TechnicalIndicators")
except Exception as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def test_basic_calculation():
    """基础计算测试"""
    print("\n🧪 测试基础指标计算...")
    
    ti = TechnicalIndicators()
    
    # 创建测试数据 - 足够长的数据
    np.random.seed(42)
    prices = 50000 + np.cumsum(np.random.randn(600) * 100)  # 600个数据点
    
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            print("计算趋势得分...")
            trend_score = ti.calculate_trend_score(prices)
            
            print("计算情绪指数...")
            emotion_index = ti.calculate_emotion_index(prices, prices, prices)
            
            # 检查警告
            overflow_warnings = [warning for warning in w 
                               if "overflow" in str(warning.message).lower()]
            empty_slice_warnings = [warning for warning in w 
                                  if "empty slice" in str(warning.message).lower()]
            
            print(f"溢出警告: {len(overflow_warnings)}")
            print(f"空切片警告: {len(empty_slice_warnings)}")
            
            # 检查结果
            valid_trend = np.sum(~np.isnan(trend_score))
            valid_emotion = np.sum(~np.isnan(emotion_index))
            
            print(f"有效趋势值: {valid_trend}/{len(trend_score)}")
            print(f"有效情绪值: {valid_emotion}/{len(emotion_index)}")
            
            if valid_trend > 0 and valid_emotion > 0:
                print("✅ 基础计算测试通过")
                return True
            else:
                print("❌ 没有有效的计算结果")
                return False
                
    except Exception as e:
        print(f"❌ 计算错误: {e}")
        return False

def test_insufficient_data():
    """数据不足测试"""
    print("\n🧪 测试数据不足处理...")
    
    ti = TechnicalIndicators()
    
    # 创建不足的数据
    short_prices = np.array([100, 101, 102, 103, 104])  # 只有5个数据点
    
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            trend_score = ti.calculate_trend_score(short_prices)
            emotion_index = ti.calculate_emotion_index(short_prices, short_prices, short_prices)
            
            # 应该全是NaN
            if np.all(np.isnan(trend_score)) and np.all(np.isnan(emotion_index)):
                print("✅ 数据不足处理正确")
                return True
            else:
                print("❌ 数据不足处理有问题")
                return False
                
    except Exception as e:
        print(f"❌ 数据不足测试错误: {e}")
        return False

def main():
    print("🔧 快速数值稳定性测试")
    print("=" * 40)
    
    test1 = test_basic_calculation()
    test2 = test_insufficient_data()
    
    if test1 and test2:
        print("\n✅ 所有测试通过！")
        return 0
    else:
        print("\n❌ 部分测试失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())