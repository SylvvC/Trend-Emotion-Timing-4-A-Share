#!/usr/bin/env python3
"""
修复版增强指标测试脚本
解决了numpy数组比较歧义的问题
"""

import asyncio
import logging
import sys
import os
import json
import numpy as np
from typing import Dict, Optional
from datetime import datetime

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

try:
    from core.technical_indicators import TechnicalIndicators
    from core.data_processor import CryptoDataProcessor
    print("✓ 核心模块导入成功")
except ImportError as e:
    print(f"✗ 核心模块导入失败: {e}")
    sys.exit(1)

def safe_array_check(data):
    """安全检查数组数据是否可用"""
    try:
        if data is None:
            return False
        if not hasattr(data, '__len__'):
            return False
        return len(data) > 0
    except:
        return False

def align_to_base(arr, base_len: int) -> Optional[np.ndarray]:
    """数据对齐函数"""
    try:
        if arr is None:
            return None
        arr = np.asarray(arr, dtype=np.float64)
        n = len(arr)
        if n == 0:
            return None
        if n >= base_len:
            return arr[-base_len:]
        else:
            padding = np.full(base_len - n, arr[0] if n > 0 else 0.0)
            return np.concatenate([padding, arr])
    except Exception as e:
        logger.warning(f"数据对齐失败: {e}")
        return np.zeros(base_len)

async def test_single_symbol_enhanced(symbol="BTC/USDT"):
    """测试单个标的的增强指标"""
    print(f"\n🧪 测试 {symbol} 增强指标输出")
    print("="*60)

    try:
        async with CryptoDataProcessor() as processor:
            # 获取增强数据
            enhanced_data = await processor.fetch_enhanced_data_for_indicators(
                symbol=symbol,
                timeframe='1h',
                days=30,
                enable_enhanced=True
            )

            if not enhanced_data:
                print(f"❌ 无法获取 {symbol} 的数据")
                return

            # 提取数据
            ohlcv = enhanced_data.get('ohlcv', {})
            oi_data = enhanced_data.get('oi', {})
            liquidation_data = enhanced_data.get('liquidation', {})
            order_flow_data = enhanced_data.get('order_flow', {})

            # 数据概览
            print(f"📊 数据概览:")
            print(f"  OHLCV: {len(ohlcv.get('close', []))} 条")
            print(f"  OI: {len(oi_data.get('values', []))} 条")
            print(f"  清算: 总计 {liquidation_data.get('total_long', 0) + liquidation_data.get('total_short', 0)} 笔")
            print(f"  订单簿: {'✅可用' if safe_array_check(order_flow_data.get('depth_0', {}).get('buy_volume')) else '❌不可用'}")

            # 创建增强指标计算器
            ti = TechnicalIndicators(enable_enhanced_indicators=True)

            # 准备基础数据
            prices = np.array(ohlcv.get('close', []))
            high = np.array(ohlcv.get('high', []))
            low = np.array(ohlcv.get('low', []))

            if len(prices) == 0:
                print("❌ 没有价格数据，无法进行测试")
                return

            print(f"\n🔶 OI 指标测试:")
            # 测试OI指标
            if safe_array_check(oi_data.get('values')):
                try:
                    oi_values = align_to_base(oi_data['values'], len(prices))

                    # OI-价格背离
                    if len(prices) >= 24:
                        oi_divergence = ti.calculate_oi_price_divergence_signal(prices, oi_values, 24)
                        print(f"  OI-价格背离(24h): 最新={oi_divergence[-1]:.3f}, 信号数={np.count_nonzero(oi_divergence)}")

                    # OI动量
                    if len(oi_values) >= 24:
                        oi_momentum = ti.calculate_oi_momentum_signal(oi_values, 24)
                        print(f"  OI动量(24h): 最新={oi_momentum[-1]:.3f}, 信号数={np.count_nonzero(oi_momentum)}")

                    # OI统计
                    print(f"  OI统计: 当前={oi_values[-1]:.0f}, 平均={np.mean(oi_values):.0f}")

                except Exception as e:
                    print(f"  ❌ OI指标计算失败: {e}")
            else:
                print("  ⚠️ OI数据不可用")

            print(f"\n⚡ 清算指标测试:")
            # 测试清算指标
            long_vals = liquidation_data.get('long', {}).get('values', [])
            short_vals = liquidation_data.get('short', {}).get('values', [])

            if safe_array_check(long_vals) and safe_array_check(short_vals):
                try:
                    long_liq = align_to_base(long_vals, len(prices))
                    short_liq = align_to_base(short_vals, len(prices))

                    # 清算压力指标
                    if len(long_liq) >= 15 and len(short_liq) >= 15:
                        pressure_signal = ti.calculate_liquidation_pressure_signal(long_liq, short_liq, 15)
                        print(f"  清算压力(15min): 最新={pressure_signal[-1]:.3f}, 信号数={np.count_nonzero(pressure_signal)}")

                    # 清算统计
                    total_long = liquidation_data.get('total_long', 0)
                    total_short = liquidation_data.get('total_short', 0)
                    if (total_long + total_short) > 0:
                        pressure_ratio = (total_short - total_long) / (total_short + total_long)
                        print(f"  清算统计: 多头={total_long:.0f}, 空头={total_short:.0f}, 压力比={pressure_ratio:.3f}")

                except Exception as e:
                    print(f"  ❌ 清算指标计算失败: {e}")
            else:
                print("  ⚠️ 清算数据不可用")

            print(f"\n📈 订单簿指标测试:")
            # 测试订单簿指标
            depth0 = order_flow_data.get('depth_0', {})
            buy_vol = depth0.get('buy_volume', [])
            sell_vol = depth0.get('sell_volume', [])

            if safe_array_check(buy_vol) and safe_array_check(sell_vol):
                try:
                    buy_volume = align_to_base(buy_vol, len(prices))
                    sell_volume = align_to_base(sell_vol, len(prices))

                    # 订单流失衡
                    if len(buy_volume) >= 10:
                        imbalance_signal = ti.calculate_order_flow_imbalance_signal(buy_volume, sell_volume, 10)
                        print(f"  订单流失衡(10): 最新={imbalance_signal[-1]:.3f}, 信号数={np.count_nonzero(imbalance_signal)}")

                    # 买卖压力
                    if len(buy_volume) >= 5:
                        pressure_signal = ti.calculate_bid_ask_pressure_signal(buy_volume, sell_volume, 5)
                        print(f"  买卖压力(5): 最新={pressure_signal[-1]:.3f}, 信号数={np.count_nonzero(pressure_signal)}")

                    # 订单流统计
                    avg_buy = np.mean(buy_volume)
                    avg_sell = np.mean(sell_volume)
                    if (avg_buy + avg_sell) > 0:
                        imbalance_ratio = (avg_buy - avg_sell) / (avg_buy + avg_sell)
                        print(f"  订单流统计: 买量={avg_buy:.0f}, 卖量={avg_sell:.0f}, 失衡比={imbalance_ratio:.3f}")

                except Exception as e:
                    print(f"  ❌ 订单簿指标计算失败: {e}")
            else:
                print("  ⚠️ 订单簿数据不可用")

            print(f"\n🎯 整体增强指标:")
            # 计算整体增强指标
            try:
                # 确保所有数据长度一致
                min_len = len(prices)
                prices_aligned = prices[-min_len:]
                high_aligned = high[-min_len:] if len(high) >= min_len else align_to_base(high, min_len)
                low_aligned = low[-min_len:] if len(low) >= min_len else align_to_base(low, min_len)

                # OI数据
                oi_values_aligned = None
                if safe_array_check(oi_data.get('values')):
                    oi_values_aligned = align_to_base(oi_data['values'], min_len)

                # 计算增强趋势分数
                enhanced_trend = ti.calculate_enhanced_trend_score(prices_aligned, oi_data=oi_values_aligned)

                # 准备订单流数据
                order_flow_formatted = None
                if safe_array_check(buy_vol) and safe_array_check(sell_vol):
                    order_flow_formatted = {
                        'buy_volume': align_to_base(buy_vol, min_len),
                        'sell_volume': align_to_base(sell_vol, min_len),
                        'bid_depth': align_to_base(buy_vol, min_len),
                        'ask_depth': align_to_base(sell_vol, min_len)
                    }

                # 准备清算数据
                liquidation_formatted = None
                if safe_array_check(long_vals) and safe_array_check(short_vals):
                    liquidation_formatted = {
                        'long_liquidations': align_to_base(long_vals, min_len),
                        'short_liquidations': align_to_base(short_vals, min_len)
                    }

                # 计算增强情绪指数
                enhanced_emotion = ti.calculate_enhanced_emotion_index(
                    high_aligned, low_aligned, prices_aligned,
                    order_flow_data=order_flow_formatted,
                    liquidation_data=liquidation_formatted
                )

                # 输出结果
                trend_score = enhanced_trend[-1] if len(enhanced_trend) > 0 else 0.0
                emotion_score = enhanced_emotion[-1] if len(enhanced_emotion) > 0 else 0.0
                timing_score = trend_score - emotion_score

                print(f"  增强趋势分数: {trend_score:.3f}")
                print(f"  增强情绪指数: {emotion_score:.3f}")
                print(f"  时机指标: {timing_score:.3f}")

                # 信号解释
                if timing_score > 0.3:
                    signal_interpretation = "🟢 看涨信号"
                elif timing_score < -0.3:
                    signal_interpretation = "🔴 看跌信号"
                else:
                    signal_interpretation = "🟡 中性信号"

                print(f"  信号解释: {signal_interpretation}")

                # 保存结果
                result = {
                    'symbol': symbol,
                    'timestamp': datetime.now().isoformat(),
                    'data_counts': {
                        'ohlcv': len(prices),
                        'oi': len(oi_data.get('values', [])),
                        'liquidation_total': liquidation_data.get('total_long', 0) + liquidation_data.get('total_short', 0),
                        'orderbook_available': safe_array_check(buy_vol)
                    },
                    'enhanced_indicators': {
                        'trend_score': float(trend_score),
                        'emotion_index': float(emotion_score),
                        'timing_indicator': float(timing_score),
                        'signal': signal_interpretation
                    }
                }

                # 保存到文件
                filename = f"enhanced_test_{symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(os.path.join(project_root, 'tests', filename), 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

                print(f"  📁 结果已保存到: {filename}")

            except Exception as e:
                print(f"  ❌ 整体指标计算失败: {e}")
                import traceback
                traceback.print_exc()

    except Exception as e:
        print(f"❌ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()

async def main():
    """主函数"""
    print("🚀 修复版增强指标测试")
    print("="*60)

    # 测试标的
    test_symbols = ["BTC/USDT", "ETH/USDT"]

    for symbol in test_symbols:
        await test_single_symbol_enhanced(symbol)

    print(f"\n✅ 测试完成！")

if __name__ == "__main__":
    asyncio.run(main())