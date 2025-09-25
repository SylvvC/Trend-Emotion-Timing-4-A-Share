#!/usr/bin/env python3
"""
增强指标输出测试脚本
测试不同标的在 LIQ、OI、Orderbook 指标计算下的输出情况

参考文件：
- @core\technical_indicators.py - 计算逻辑实现
- @services\fast_scanner.py - 数据获取逻辑
"""

import asyncio
import logging
import sys
import os
import json
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    from core.technical_indicators import TechnicalIndicators
    from core.data_processor import CryptoDataProcessor
    logger.info("✓ 核心模块导入成功")
except ImportError as e:
    logger.error(f"✗ 核心模块导入失败: {e}")
    sys.exit(1)

class EnhancedIndicatorsTester:
    """增强指标测试器"""

    def __init__(self):
        self.data_processor = None  # 将在 __aenter__ 中初始化
        self.ti_enhanced = TechnicalIndicators(enable_enhanced_indicators=True)
        self.ti_standard = TechnicalIndicators(enable_enhanced_indicators=False)

        # 测试标的列表
        self.test_symbols = [
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT",
            "ADA/USDT", "DOGE/USDT", "MATIC/USDT", "DOT/USDT",
            "AVAX/USDT", "LINK/USDT"
        ]

        # 结果收集
        self.results = {}

    async def __aenter__(self):
        self.data_processor = CryptoDataProcessor()
        await self.data_processor.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.data_processor:
            await self.data_processor.__aexit__(exc_type, exc_val, exc_tb)

    def align_to_base(self, arr: np.ndarray, base_len: int) -> Optional[np.ndarray]:
        """数据对齐函数 - 参考fast_scanner.py中的实现"""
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

    async def fetch_symbol_data(self, symbol: str) -> Dict[str, Any]:
        """获取单个标的的增强数据"""
        try:
            logger.info(f"🔍 获取 {symbol} 数据...")

            # 获取增强数据
            enhanced = await self.data_processor.fetch_enhanced_data_for_indicators(
                symbol=symbol,
                timeframe='1h',
                days=30,  # 30天数据足够测试
                enable_enhanced=True
            )

            if not enhanced:
                logger.warning(f"{symbol}: 无法获取增强数据")
                return None

            return enhanced

        except Exception as e:
            logger.error(f"{symbol}: 数据获取失败: {e}")
            return None

    def analyze_oi_indicators(self, symbol: str, prices: np.ndarray, oi_data: Dict) -> Dict:
        """分析OI指标输出"""
        results = {
            'symbol': symbol,
            'data_available': len(oi_data.get('values', [])) > 0,
            'data_count': len(oi_data.get('values', [])),
            'indicators': {}
        }

        if not results['data_available']:
            logger.warning(f"{symbol}: OI数据不可用")
            return results

        try:
            oi_values = self.align_to_base(oi_data.get('values'), len(prices))

            if oi_values is not None:
                # 测试OI-价格背离指标 (1天和3天周期)
                for period_hours in [24, 72]:
                    period_points = period_hours  # 简化为小时数
                    if len(prices) >= period_points:
                        divergence_signal = self.ti_enhanced.calculate_oi_price_divergence_signal(
                            prices, oi_values, period_points
                        )
                        results['indicators'][f'oi_divergence_{period_hours}h'] = {
                            'latest_value': float(divergence_signal[-1]) if len(divergence_signal) > 0 else 0.0,
                            'signal_count': int(np.count_nonzero(divergence_signal)),
                            'buy_signals': int(np.sum(divergence_signal == 1.0)),
                            'sell_signals': int(np.sum(divergence_signal == -1.0)),
                            'range': [float(np.min(divergence_signal)), float(np.max(divergence_signal))]
                        }

                # 测试OI动量指标 (1天和7天周期)
                for period_hours in [24, 168]:
                    period_points = period_hours
                    if len(oi_values) >= period_points:
                        momentum_signal = self.ti_enhanced.calculate_oi_momentum_signal(
                            oi_values, period_points
                        )
                        results['indicators'][f'oi_momentum_{period_hours}h'] = {
                            'latest_value': float(momentum_signal[-1]) if len(momentum_signal) > 0 else 0.0,
                            'signal_count': int(np.count_nonzero(momentum_signal)),
                            'acceleration_signals': int(np.sum(momentum_signal == 1.0)),
                            'exhaustion_signals': int(np.sum(momentum_signal == -1.0)),
                            'range': [float(np.min(momentum_signal)), float(np.max(momentum_signal))]
                        }

                # OI统计信息
                results['oi_stats'] = {
                    'mean_value': float(np.mean(oi_values)),
                    'current_value': float(oi_values[-1]),
                    'min_value': float(np.min(oi_values)),
                    'max_value': float(np.max(oi_values)),
                    'volatility': float(np.std(oi_values))
                }

        except Exception as e:
            logger.error(f"{symbol}: OI指标计算失败: {e}")
            results['error'] = str(e)

        return results

    def analyze_liquidation_indicators(self, symbol: str, liquidation_data: Dict) -> Dict:
        """分析清算指标输出"""
        results = {
            'symbol': symbol,
            'data_available': liquidation_data.get('total_long', 0) + liquidation_data.get('total_short', 0) > 0,
            'total_long': liquidation_data.get('total_long', 0),
            'total_short': liquidation_data.get('total_short', 0),
            'indicators': {}
        }

        if not results['data_available']:
            logger.warning(f"{symbol}: 清算数据不可用")
            return results

        try:
            long_liq = liquidation_data.get('long', {}).get('values', [])
            short_liq = liquidation_data.get('short', {}).get('values', [])

            if len(long_liq) > 0 and len(short_liq) > 0:
                long_liq = np.array(long_liq)
                short_liq = np.array(short_liq)

                # 测试清算压力指标 (15分钟和30分钟周期)
                for period in [15, 30]:
                    if len(long_liq) >= period:
                        pressure_signal = self.ti_enhanced.calculate_liquidation_pressure_signal(
                            long_liq, short_liq, period
                        )
                        results['indicators'][f'liquidation_pressure_{period}min'] = {
                            'latest_value': float(pressure_signal[-1]) if len(pressure_signal) > 0 else 0.0,
                            'signal_count': int(np.count_nonzero(pressure_signal)),
                            'panic_signals': int(np.sum(pressure_signal == 1.0)),
                            'greed_signals': int(np.sum(pressure_signal == -1.0)),
                            'range': [float(np.min(pressure_signal)), float(np.max(pressure_signal))]
                        }

                # 清算统计信息
                results['liquidation_stats'] = {
                    'long_liquidation_mean': float(np.mean(long_liq)),
                    'short_liquidation_mean': float(np.mean(short_liq)),
                    'long_liquidation_current': float(long_liq[-1]) if len(long_liq) > 0 else 0.0,
                    'short_liquidation_current': float(short_liq[-1]) if len(short_liq) > 0 else 0.0,
                    'pressure_ratio': results['total_short'] / (results['total_long'] + results['total_short']) if (results['total_long'] + results['total_short']) > 0 else 0.0
                }

        except Exception as e:
            logger.error(f"{symbol}: 清算指标计算失败: {e}")
            results['error'] = str(e)

        return results

    def analyze_orderbook_indicators(self, symbol: str, order_flow_data: Dict) -> Dict:
        """分析订单簿指标输出"""
        results = {
            'symbol': symbol,
            'data_available': len(order_flow_data.get('depth_0', {}).get('pressure', [])) > 0,
            'indicators': {}
        }

        if not results['data_available']:
            logger.warning(f"{symbol}: 订单簿数据不可用")
            return results

        try:
            depth0 = order_flow_data.get('depth_0', {})
            buy_volume = np.array(depth0.get('buy_volume', []))
            sell_volume = np.array(depth0.get('sell_volume', []))

            if len(buy_volume) > 0 and len(sell_volume) > 0:
                # 测试订单流失衡指标 (5, 10, 20, 50周期)
                for period in [5, 10, 20, 50]:
                    if len(buy_volume) >= period:
                        imbalance_signal = self.ti_enhanced.calculate_order_flow_imbalance_signal(
                            buy_volume, sell_volume, period
                        )
                        results['indicators'][f'order_flow_imbalance_{period}'] = {
                            'latest_value': float(imbalance_signal[-1]) if len(imbalance_signal) > 0 else 0.0,
                            'signal_count': int(np.count_nonzero(imbalance_signal)),
                            'bullish_signals': int(np.sum(imbalance_signal == 1.0)),
                            'bearish_signals': int(np.sum(imbalance_signal == -1.0)),
                            'range': [float(np.min(imbalance_signal)), float(np.max(imbalance_signal))]
                        }

                # 测试买卖压力比率指标 (3, 5, 10, 15周期)
                bid_depth = buy_volume  # 简化处理
                ask_depth = sell_volume
                for period in [3, 5, 10, 15]:
                    if len(bid_depth) >= period:
                        pressure_signal = self.ti_enhanced.calculate_bid_ask_pressure_signal(
                            bid_depth, ask_depth, period
                        )
                        results['indicators'][f'bid_ask_pressure_{period}'] = {
                            'latest_value': float(pressure_signal[-1]) if len(pressure_signal) > 0 else 0.0,
                            'signal_count': int(np.count_nonzero(pressure_signal)),
                            'buying_pressure': int(np.sum(pressure_signal == 1.0)),
                            'selling_pressure': int(np.sum(pressure_signal == -1.0)),
                            'range': [float(np.min(pressure_signal)), float(np.max(pressure_signal))]
                        }

                # 订单流统计信息
                results['orderbook_stats'] = {
                    'buy_volume_mean': float(np.mean(buy_volume)),
                    'sell_volume_mean': float(np.mean(sell_volume)),
                    'buy_volume_current': float(buy_volume[-1]),
                    'sell_volume_current': float(sell_volume[-1]),
                    'imbalance_ratio': (float(np.mean(buy_volume)) - float(np.mean(sell_volume))) / (float(np.mean(buy_volume)) + float(np.mean(sell_volume))) if (float(np.mean(buy_volume)) + float(np.mean(sell_volume))) > 0 else 0.0
                }

        except Exception as e:
            logger.error(f"{symbol}: 订单簿指标计算失败: {e}")
            results['error'] = str(e)

        return results

    async def test_single_symbol(self, symbol: str) -> Dict:
        """测试单个标的的所有增强指标"""
        logger.info(f"\n🧪 测试标的: {symbol}")

        # 获取数据
        enhanced_data = await self.fetch_symbol_data(symbol)
        if not enhanced_data:
            return {'symbol': symbol, 'error': '数据获取失败'}

        result = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'data_summary': {
                'ohlcv_count': len(enhanced_data.get('ohlcv', {}).get('close', [])),
                'oi_count': len(enhanced_data.get('oi', {}).get('values', [])),
                'liquidation_total': enhanced_data.get('liquidation', {}).get('total_long', 0) + enhanced_data.get('liquidation', {}).get('total_short', 0),
                'orderbook_available': len(enhanced_data.get('order_flow', {}).get('depth_0', {}).get('pressure', [])) > 0
            }
        }

        ohlcv = enhanced_data.get('ohlcv', {})
        prices = ohlcv.get('close', [])

        if len(prices) == 0:
            result['error'] = 'OHLCV数据不可用'
            return result

        prices = np.array(prices)

        # 测试OI指标
        logger.info(f"  📊 测试 {symbol} OI指标...")
        result['oi_analysis'] = self.analyze_oi_indicators(
            symbol, prices, enhanced_data.get('oi', {})
        )

        # 测试清算指标
        logger.info(f"  ⚡ 测试 {symbol} 清算指标...")
        result['liquidation_analysis'] = self.analyze_liquidation_indicators(
            symbol, enhanced_data.get('liquidation', {})
        )

        # 测试订单簿指标
        logger.info(f"  📈 测试 {symbol} 订单簿指标...")
        result['orderbook_analysis'] = self.analyze_orderbook_indicators(
            symbol, enhanced_data.get('order_flow', {})
        )

        # 计算整体增强指标
        try:
            enhanced_trend = self.ti_enhanced.calculate_enhanced_trend_score(
                prices,
                oi_data=self.align_to_base(enhanced_data.get('oi', {}).get('values'), len(prices))
            )

            enhanced_emotion = self.ti_enhanced.calculate_enhanced_emotion_index(
                ohlcv.get('high', []),
                ohlcv.get('low', []),
                prices,
                order_flow_data=self._format_order_flow_data(enhanced_data.get('order_flow', {}), len(prices)),
                liquidation_data=self._format_liquidation_data(enhanced_data.get('liquidation', {}), len(prices))
            )

            result['overall_indicators'] = {
                'enhanced_trend_score': float(enhanced_trend[-1]) if len(enhanced_trend) > 0 else 0.0,
                'enhanced_emotion_index': float(enhanced_emotion[-1]) if len(enhanced_emotion) > 0 else 0.0,
                'timing_indicator': float(enhanced_trend[-1] - enhanced_emotion[-1]) if len(enhanced_trend) > 0 and len(enhanced_emotion) > 0 else 0.0
            }

        except Exception as e:
            logger.error(f"{symbol}: 整体指标计算失败: {e}")
            result['overall_indicators'] = {'error': str(e)}

        return result

    def _format_order_flow_data(self, order_flow_data: Dict, target_len: int) -> Optional[Dict]:
        """格式化订单流数据用于指标计算"""
        depth0 = order_flow_data.get('depth_0', {})
        buy_volume_raw = depth0.get('buy_volume', [])

        # 检查是否有买量数据
        if not hasattr(buy_volume_raw, '__len__') or len(buy_volume_raw) == 0:
            return None

        buy_volume = self.align_to_base(np.array(buy_volume_raw), target_len)
        sell_volume = self.align_to_base(np.array(depth0.get('sell_volume', [])), target_len)

        if buy_volume is None or sell_volume is None:
            return None

        return {
            'buy_volume': buy_volume,
            'sell_volume': sell_volume,
            'bid_depth': buy_volume,
            'ask_depth': sell_volume
        }

    def _format_liquidation_data(self, liquidation_data: Dict, target_len: int) -> Optional[Dict]:
        """格式化清算数据用于指标计算"""
        long_vals = liquidation_data.get('long', {}).get('values', [])
        short_vals = liquidation_data.get('short', {}).get('values', [])

        # 安全地检查数据是否存在
        if not hasattr(long_vals, '__len__') or len(long_vals) == 0:
            return None
        if not hasattr(short_vals, '__len__') or len(short_vals) == 0:
            return None

        long_liq = self.align_to_base(np.array(long_vals), target_len)
        short_liq = self.align_to_base(np.array(short_vals), target_len)

        if long_liq is None or short_liq is None:
            return None

        return {
            'long_liquidations': long_liq,
            'short_liquidations': short_liq
        }

    async def run_comprehensive_test(self) -> Dict:
        """运行全面的增强指标测试"""
        logger.info("🚀 开始增强指标全面测试")
        logger.info(f"📋 测试标的: {', '.join(self.test_symbols)}")

        results = {
            'test_info': {
                'timestamp': datetime.now().isoformat(),
                'symbols_tested': self.test_symbols,
                'test_type': 'Enhanced Indicators Output Test'
            },
            'symbol_results': {},
            'summary': {}
        }

        # 测试每个标的
        successful_tests = 0
        failed_tests = 0

        for symbol in self.test_symbols:
            try:
                result = await self.test_single_symbol(symbol)
                results['symbol_results'][symbol] = result

                if 'error' in result:
                    failed_tests += 1
                else:
                    successful_tests += 1

            except Exception as e:
                logger.error(f"{symbol}: 测试失败: {e}")
                results['symbol_results'][symbol] = {
                    'symbol': symbol,
                    'error': str(e),
                    'timestamp': datetime.now().isoformat()
                }
                failed_tests += 1

        # 生成测试总结
        results['summary'] = self.generate_test_summary(results['symbol_results'])
        results['test_info']['successful_tests'] = successful_tests
        results['test_info']['failed_tests'] = failed_tests
        results['test_info']['total_tests'] = len(self.test_symbols)

        return results

    def generate_test_summary(self, symbol_results: Dict) -> Dict:
        """生成测试总结"""
        summary = {
            'data_availability': {
                'oi_available': 0,
                'liquidation_available': 0,
                'orderbook_available': 0
            },
            'indicator_statistics': {
                'oi_indicators': {},
                'liquidation_indicators': {},
                'orderbook_indicators': {}
            },
            'signal_distribution': {
                'buy_signals': 0,
                'sell_signals': 0,
                'neutral_signals': 0
            }
        }

        for symbol, result in symbol_results.items():
            if 'error' in result:
                continue

            # 数据可用性统计
            if result.get('oi_analysis', {}).get('data_available'):
                summary['data_availability']['oi_available'] += 1
            if result.get('liquidation_analysis', {}).get('data_available'):
                summary['data_availability']['liquidation_available'] += 1
            if result.get('orderbook_analysis', {}).get('data_available'):
                summary['data_availability']['orderbook_available'] += 1

            # 信号统计
            for analysis_type in ['oi_analysis', 'liquidation_analysis', 'orderbook_analysis']:
                analysis = result.get(analysis_type, {})
                indicators = analysis.get('indicators', {})

                for indicator_name, indicator_data in indicators.items():
                    if analysis_type == 'oi_analysis':
                        category = 'oi_indicators'
                    elif analysis_type == 'liquidation_analysis':
                        category = 'liquidation_indicators'
                    else:
                        category = 'orderbook_indicators'

                    if indicator_name not in summary['indicator_statistics'][category]:
                        summary['indicator_statistics'][category][indicator_name] = {
                            'total_signals': 0,
                            'positive_signals': 0,
                            'negative_signals': 0,
                            'symbols_with_data': 0
                        }

                    stats = summary['indicator_statistics'][category][indicator_name]
                    stats['symbols_with_data'] += 1
                    stats['total_signals'] += indicator_data.get('signal_count', 0)

                    # 根据不同指标类型统计正负信号
                    if 'buy_signals' in indicator_data:
                        stats['positive_signals'] += indicator_data['buy_signals']
                    if 'sell_signals' in indicator_data:
                        stats['negative_signals'] += indicator_data['sell_signals']
                    elif 'bullish_signals' in indicator_data:
                        stats['positive_signals'] += indicator_data['bullish_signals']
                    elif 'bearish_signals' in indicator_data:
                        stats['negative_signals'] += indicator_data['bearish_signals']
                    elif 'panic_signals' in indicator_data:
                        stats['positive_signals'] += indicator_data['panic_signals']
                    elif 'greed_signals' in indicator_data:
                        stats['negative_signals'] += indicator_data['greed_signals']

        return summary

    def print_results(self, results: Dict):
        """打印测试结果"""
        print("\n" + "="*80)
        print("🧪 增强指标输出测试结果")
        print("="*80)

        # 测试信息
        test_info = results['test_info']
        print(f"\n📊 测试概览:")
        print(f"   测试时间: {test_info['timestamp']}")
        print(f"   总测试数: {test_info['total_tests']}")
        print(f"   成功: {test_info['successful_tests']} | 失败: {test_info['failed_tests']}")

        # 数据可用性
        availability = results['summary']['data_availability']
        print(f"\n📈 数据可用性:")
        print(f"   OI数据可用: {availability['oi_available']}/{test_info['total_tests']} ({availability['oi_available']/test_info['total_tests']*100:.1f}%)")
        print(f"   清算数据可用: {availability['liquidation_available']}/{test_info['total_tests']} ({availability['liquidation_available']/test_info['total_tests']*100:.1f}%)")
        print(f"   订单簿数据可用: {availability['orderbook_available']}/{test_info['total_tests']} ({availability['orderbook_available']/test_info['total_tests']*100:.1f}%)")

        # 指标统计
        print(f"\n🎯 指标信号统计:")
        for category, indicators in results['summary']['indicator_statistics'].items():
            if not indicators:
                continue

            category_name = {
                'oi_indicators': 'OI指标',
                'liquidation_indicators': '清算指标',
                'orderbook_indicators': '订单簿指标'
            }.get(category, category)

            print(f"\n   {category_name}:")
            for indicator_name, stats in indicators.items():
                print(f"     {indicator_name}:")
                print(f"       数据标的: {stats['symbols_with_data']}")
                print(f"       总信号数: {stats['total_signals']}")
                print(f"       正信号: {stats['positive_signals']} | 负信号: {stats['negative_signals']}")

        # 详细结果
        print(f"\n📋 标的详细结果:")
        for symbol, result in results['symbol_results'].items():
            if 'error' in result:
                print(f"   ❌ {symbol}: {result['error']}")
            else:
                print(f"   ✅ {symbol}:")
                summary = result.get('data_summary', {})
                print(f"      OHLCV: {summary.get('ohlcv_count', 0)}条")
                print(f"      OI: {summary.get('oi_count', 0)}条")
                print(f"      清算: {summary.get('liquidation_total', 0)}笔")
                print(f"      订单簿: {'可用' if summary.get('orderbook_available') else '不可用'}")

                # 显示最新指标值
                overall = result.get('overall_indicators', {})
                if 'error' not in overall:
                    print(f"      增强趋势: {overall.get('enhanced_trend_score', 0):.3f}")
                    print(f"      增强情绪: {overall.get('enhanced_emotion_index', 0):.3f}")
                    print(f"      时机指标: {overall.get('timing_indicator', 0):.3f}")

    async def save_results(self, results: Dict, filename: str = None):
        """保存测试结果到文件"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"enhanced_indicators_test_{timestamp}.json"

        filepath = os.path.join(project_root, "tests", filename)

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            logger.info(f"📁 测试结果已保存到: {filepath}")
        except Exception as e:
            logger.error(f"保存结果失败: {e}")

async def main():
    """主函数"""
    print("🚀 启动增强指标输出测试...")

    async with EnhancedIndicatorsTester() as tester:
        try:
            # 运行全面测试
            results = await tester.run_comprehensive_test()

            # 显示结果
            tester.print_results(results)

            # 保存结果
            await tester.save_results(results)

            print(f"\n✅ 测试完成!")

        except KeyboardInterrupt:
            print(f"\n⚠️  测试被用户中断")
        except Exception as e:
            logger.error(f"测试过程中发生错误: {e}")
            print(f"\n❌ 测试失败: {e}")

if __name__ == "__main__":
    asyncio.run(main())