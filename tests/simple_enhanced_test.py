#!/usr/bin/env python3
"""
简化版增强指标测试脚本
解决导入问题的版本
"""

import asyncio
import logging
import sys
import os
import json
import numpy as np
from typing import Dict, Optional, Any
from datetime import datetime

# 确保正确的路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
sys.path.insert(0, project_root)

print(f"当前目录: {current_dir}")
print(f"项目根目录: {project_root}")

# Configure simple logging
logging.basicConfig(level=logging.WARNING)  # 减少噪音
logger = logging.getLogger(__name__)

# 尝试导入
try:
    from core.technical_indicators import TechnicalIndicators
    print("✓ TechnicalIndicators 导入成功")
except ImportError as e:
    print(f"✗ TechnicalIndicators 导入失败: {e}")
    print("请确保在项目根目录运行此脚本")
    sys.exit(1)

try:
    from core.data_processor import CryptoDataProcessor
    print("✓ CryptoDataProcessor 导入成功")
except ImportError as e:
    print(f"✗ CryptoDataProcessor 导入失败: {e}")
    print("将使用模拟数据进行测试")
    CryptoDataProcessor = None

def generate_mock_data(symbol="BTC/USDT", days=30):
    """生成模拟测试数据"""
    np.random.seed(42)

    # 基础OHLCV数据
    base_price = 50000
    prices = [base_price]
    for i in range(days * 24):  # 每小时一个数据点
        change = np.random.normal(0, 0.01)
        prices.append(prices[-1] * (1 + change))

    prices = np.array(prices[1:])
    high = prices * (1 + np.random.uniform(0.005, 0.02, len(prices)))
    low = prices * (1 - np.random.uniform(0.005, 0.02, len(prices)))

    ohlcv = {
        'open': np.roll(prices, 1),
        'high': high,
        'low': low,
        'close': prices,
        'volume': np.random.uniform(1000, 5000, len(prices))
    }
    ohlcv['open'][0] = prices[0]

    # OI数据
    oi_data = {
        'timestamps': np.arange(len(prices)) * 3600000,
        'values': np.random.uniform(1e9, 5e9, len(prices)),
        'count': len(prices)
    }

    # 清算数据
    liquidation_data = {
        'long': {
            'timestamps': np.arange(len(prices)) * 3600000,
            'values': np.random.uniform(10000, 100000, len(prices))
        },
        'short': {
            'timestamps': np.arange(len(prices)) * 3600000,
            'values': np.random.uniform(5000, 80000, len(prices))
        },
        'total_long': 50000000,
        'total_short': 30000000
    }

    # 订单流数据
    order_flow_data = {
        'depth_0': {
            'timestamps': np.arange(len(prices)),
            'buy_volume': np.random.uniform(100, 1000, len(prices)),
            'sell_volume': np.random.uniform(100, 1000, len(prices)),
            'pressure': np.random.uniform(-0.5, 0.5, len(prices))
        }
    }

    return {
        'ohlcv': ohlcv,
        'oi': oi_data,
        'liquidation': liquidation_data,
        'order_flow': order_flow_data,
        'symbol': symbol,
        'timeframe': '1h',
        'enhanced_enabled': True
    }

async def test_enhanced_indicators(symbol="BTC/USDT"):
    """测试增强指标"""
    print(f"\n🧪 测试 {symbol} 增强指标")
    print("="*50)

    # 创建增强指标计算器
    ti = TechnicalIndicators(enable_enhanced_indicators=True)
    print(f"✓ 增强指标已启用")

    # 获取数据
    if CryptoDataProcessor:
        try:
            async with CryptoDataProcessor() as processor:
                print("📡 尝试获取真实数据...")
                enhanced_data = await processor.fetch_enhanced_data_for_indicators(
                    symbol=symbol,
                    timeframe='1h',
                    days=7,
                    enable_enhanced=True
                )
                print("✓ 真实数据获取成功")
        except Exception as e:
            print(f"⚠️  真实数据获取失败: {e}")
            print("📊 使用模拟数据进行测试")
            enhanced_data = generate_mock_data(symbol)
    else:
        print("📊 使用模拟数据进行测试")
        enhanced_data = generate_mock_data(symbol)

    ohlcv = enhanced_data['ohlcv']
    oi_data = enhanced_data['oi']
    liquidation_data = enhanced_data['liquidation']
    order_flow_data = enhanced_data['order_flow']

    print(f"📈 数据概览:")
    print(f"  OHLCV: {len(ohlcv['close'])} 条")
    print(f"  OI: {len(oi_data['values'])} 条")
    print(f"  清算: 多头{len(liquidation_data['long']['values'])} + 空头{len(liquidation_data['short']['values'])} 条")
    print(f"  订单流: {len(order_flow_data['depth_0']['buy_volume'])} 条")

    # 测试OI指标
    print(f"\n🔶 OI指标测试:")
    try:
        prices = ohlcv['close']
        oi_values = oi_data['values']

        # 确保数据长度一致
        min_len = min(len(prices), len(oi_values))
        prices = prices[-min_len:]
        oi_values = oi_values[-min_len:]

        # OI-价格背离指标
        if len(prices) >= 24:
            divergence_24h = ti.calculate_oi_price_divergence_signal(prices, oi_values, 24)
            latest_divergence = divergence_24h[-1] if len(divergence_24h) > 0 else 0.0
            signal_count = np.count_nonzero(divergence_24h)
            print(f"  OI-价格背离(24h): 最新值={latest_divergence:.3f}, 信号数={signal_count}")

        # OI动量指标
        if len(oi_values) >= 24:
            momentum_24h = ti.calculate_oi_momentum_signal(oi_values, 24)
            latest_momentum = momentum_24h[-1] if len(momentum_24h) > 0 else 0.0
            momentum_signals = np.count_nonzero(momentum_24h)
            print(f"  OI动量(24h): 最新值={latest_momentum:.3f}, 信号数={momentum_signals}")

    except Exception as e:
        print(f"  ❌ OI指标计算失败: {e}")

    # 测试清算指标
    print(f"\n⚡ 清算指标测试:")
    try:
        long_liq = np.array(liquidation_data['long']['values'])
        short_liq = np.array(liquidation_data['short']['values'])

        if len(long_liq) >= 15 and len(short_liq) >= 15:
            pressure_15min = ti.calculate_liquidation_pressure_signal(long_liq, short_liq, 15)
            latest_pressure = pressure_15min[-1] if len(pressure_15min) > 0 else 0.0
            pressure_signals = np.count_nonzero(pressure_15min)
            print(f"  清算压力(15min): 最新值={latest_pressure:.3f}, 信号数={pressure_signals}")

            # 计算清算统计
            total_long = np.sum(long_liq[-24:]) if len(long_liq) >= 24 else np.sum(long_liq)
            total_short = np.sum(short_liq[-24:]) if len(short_liq) >= 24 else np.sum(short_liq)
            pressure_ratio = (total_short - total_long) / (total_short + total_long) if (total_short + total_long) > 0 else 0
            print(f"  清算统计: 多头={total_long:.0f}, 空头={total_short:.0f}, 压力比={pressure_ratio:.3f}")

    except Exception as e:
        print(f"  ❌ 清算指标计算失败: {e}")

    # 测试订单流指标
    print(f"\n📈 订单流指标测试:")
    try:
        buy_volume = np.array(order_flow_data['depth_0']['buy_volume'])
        sell_volume = np.array(order_flow_data['depth_0']['sell_volume'])

        if len(buy_volume) >= 10 and len(sell_volume) >= 10:
            # 订单流失衡
            imbalance_10 = ti.calculate_order_flow_imbalance_signal(buy_volume, sell_volume, 10)
            latest_imbalance = imbalance_10[-1] if len(imbalance_10) > 0 else 0.0
            imbalance_signals = np.count_nonzero(imbalance_10)
            print(f"  订单流失衡(10): 最新值={latest_imbalance:.3f}, 信号数={imbalance_signals}")

            # 买卖压力
            if len(buy_volume) >= 5:
                pressure_5 = ti.calculate_bid_ask_pressure_signal(buy_volume, sell_volume, 5)
                latest_bid_ask = pressure_5[-1] if len(pressure_5) > 0 else 0.0
                pressure_signals = np.count_nonzero(pressure_5)
                print(f"  买卖压力(5): 最新值={latest_bid_ask:.3f}, 信号数={pressure_signals}")

            # 订单流统计
            avg_buy = np.mean(buy_volume[-24:]) if len(buy_volume) >= 24 else np.mean(buy_volume)
            avg_sell = np.mean(sell_volume[-24:]) if len(sell_volume) >= 24 else np.mean(sell_volume)
            imbalance_ratio = (avg_buy - avg_sell) / (avg_buy + avg_sell) if (avg_buy + avg_sell) > 0 else 0
            print(f"  订单流统计: 买量={avg_buy:.0f}, 卖量={avg_sell:.0f}, 失衡比={imbalance_ratio:.3f}")

    except Exception as e:
        print(f"  ❌ 订单流指标计算失败: {e}")

    # 计算整体增强指标
    print(f"\n🎯 整体增强指标:")
    try:
        # 准备数据
        prices = ohlcv['close']
        high = ohlcv['high']
        low = ohlcv['low']

        # 对齐数据长度
        min_len = min(len(prices), len(high), len(low))
        prices = prices[-min_len:]
        high = high[-min_len:]
        low = low[-min_len:]

        # 计算增强趋势分数
        oi_values = None
        if len(oi_data['values']) > 0:
            oi_values = oi_data['values'][-min_len:] if len(oi_data['values']) >= min_len else oi_data['values']

        enhanced_trend = ti.calculate_enhanced_trend_score(prices, oi_data=oi_values)

        # 准备订单流数据
        order_flow_formatted = None
        if len(order_flow_data['depth_0']['buy_volume']) >= min_len:
            order_flow_formatted = {
                'buy_volume': order_flow_data['depth_0']['buy_volume'][-min_len:],
                'sell_volume': order_flow_data['depth_0']['sell_volume'][-min_len:],
                'bid_depth': order_flow_data['depth_0']['buy_volume'][-min_len:],
                'ask_depth': order_flow_data['depth_0']['sell_volume'][-min_len:]
            }

        # 准备清算数据
        liquidation_formatted = None
        if len(liquidation_data['long']['values']) >= min_len:
            liquidation_formatted = {
                'long_liquidations': liquidation_data['long']['values'][-min_len:],
                'short_liquidations': liquidation_data['short']['values'][-min_len:]
            }

        # 计算增强情绪指数
        enhanced_emotion = ti.calculate_enhanced_emotion_index(
            high, low, prices,
            order_flow_data=order_flow_formatted,
            liquidation_data=liquidation_formatted
        )

        # 显示结果
        trend_score = enhanced_trend[-1] if len(enhanced_trend) > 0 else 0.0
        emotion_score = enhanced_emotion[-1] if len(enhanced_emotion) > 0 else 0.0
        timing_score = trend_score - emotion_score

        print(f"  增强趋势分数: {trend_score:.3f}")
        print(f"  增强情绪指数: {emotion_score:.3f}")
        print(f"  时机指标: {timing_score:.3f}")

        # 简单信号解释
        if timing_score > 0.3:
            signal = "🟢 看涨信号"
        elif timing_score < -0.3:
            signal = "🔴 看跌信号"
        else:
            signal = "🟡 中性信号"
        print(f"  信号解释: {signal}")

    except Exception as e:
        print(f"  ❌ 整体指标计算失败: {e}")

    print(f"\n✅ {symbol} 测试完成!")

async def main():
    """主函数"""
    print("🚀 简化版增强指标测试")
    print("="*50)

    # 测试标的列表
    test_symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT"]

    try:
        for symbol in test_symbols[:2]:  # 只测试前2个
            await test_enhanced_indicators(symbol)

        print(f"\n🎉 测试完成!")
        print("如果看到上面的数据输出，说明增强指标功能正常工作。")

    except KeyboardInterrupt:
        print(f"\n⚠️  测试被用户中断")
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())