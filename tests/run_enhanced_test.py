#!/usr/bin/env python3
"""
增强指标测试快速启动脚本
简化版本，便于快速测试单个标的或小范围测试
"""

import asyncio
import logging
import sys
import os

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from tests.test_enhanced_indicators_output import EnhancedIndicatorsTester

# Configure logging
logging.basicConfig(level=logging.WARNING)  # 减少日志噪音
logger = logging.getLogger(__name__)

async def quick_test(symbols=None, save_to_file=True):
    """快速测试指定标的"""
    if symbols is None:
        # 默认测试几个主流标的
        symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT"]

    print(f"🧪 快速测试增强指标 - 标的: {', '.join(symbols)}")

    # 创建测试器并修改测试标的
    async with EnhancedIndicatorsTester() as tester:
        tester.test_symbols = symbols

        try:
            results = await tester.run_comprehensive_test()
            tester.print_results(results)

            if save_to_file:
                await tester.save_results(results, "quick_enhanced_test.json")

        except Exception as e:
            print(f"❌ 测试失败: {e}")

async def single_symbol_test(symbol="BTC/USDT"):
    """单个标的详细测试"""
    print(f"🎯 单个标的详细测试: {symbol}")

    async with EnhancedIndicatorsTester() as tester:
        try:
            result = await tester.test_single_symbol(symbol)

            if 'error' in result:
                print(f"❌ {symbol} 测试失败: {result['error']}")
                return

            print(f"\n📊 {symbol} 测试结果:")
            print("="*50)

            # 数据概览
            summary = result.get('data_summary', {})
            print(f"数据概览:")
            print(f"  OHLCV数据: {summary.get('ohlcv_count', 0)}条")
            print(f"  OI数据: {summary.get('oi_count', 0)}条")
            print(f"  清算数据: {summary.get('liquidation_total', 0)}笔")
            print(f"  订单簿数据: {'✅可用' if summary.get('orderbook_available') else '❌不可用'}")

            # OI指标结果
            oi_analysis = result.get('oi_analysis', {})
            if oi_analysis.get('data_available'):
                print(f"\n🔶 OI指标分析:")
                for indicator, data in oi_analysis.get('indicators', {}).items():
                    print(f"  {indicator}: 最新值={data['latest_value']:.3f}, 信号数={data['signal_count']}")

                oi_stats = oi_analysis.get('oi_stats', {})
                print(f"  OI统计: 当前={oi_stats.get('current_value', 0):.0f}, 平均={oi_stats.get('mean_value', 0):.0f}")

            # 清算指标结果
            liq_analysis = result.get('liquidation_analysis', {})
            if liq_analysis.get('data_available'):
                print(f"\n⚡ 清算指标分析:")
                for indicator, data in liq_analysis.get('indicators', {}).items():
                    print(f"  {indicator}: 最新值={data['latest_value']:.3f}, 信号数={data['signal_count']}")

                liq_stats = liq_analysis.get('liquidation_stats', {})
                print(f"  清算统计: 多头={liq_stats.get('long_liquidation_current', 0):.0f}, 空头={liq_stats.get('short_liquidation_current', 0):.0f}")

            # 订单簿指标结果
            ob_analysis = result.get('orderbook_analysis', {})
            if ob_analysis.get('data_available'):
                print(f"\n📈 订单簿指标分析:")
                indicators = ob_analysis.get('indicators', {})

                # 显示部分关键指标
                key_indicators = [k for k in indicators.keys() if 'imbalance_10' in k or 'pressure_5' in k]
                for indicator in key_indicators:
                    if indicator in indicators:
                        data = indicators[indicator]
                        print(f"  {indicator}: 最新值={data['latest_value']:.3f}, 信号数={data['signal_count']}")

                ob_stats = ob_analysis.get('orderbook_stats', {})
                print(f"  订单流统计: 买量={ob_stats.get('buy_volume_current', 0):.0f}, 卖量={ob_stats.get('sell_volume_current', 0):.0f}")
                print(f"  失衡率: {ob_stats.get('imbalance_ratio', 0):.3f}")

            # 整体指标
            overall = result.get('overall_indicators', {})
            if 'error' not in overall:
                print(f"\n🎯 整体增强指标:")
                print(f"  增强趋势分数: {overall.get('enhanced_trend_score', 0):.3f}")
                print(f"  增强情绪指数: {overall.get('enhanced_emotion_index', 0):.3f}")
                print(f"  时机指标: {overall.get('timing_indicator', 0):.3f}")

                # 简单解释
                timing = overall.get('timing_indicator', 0)
                if timing > 0.3:
                    signal = "🟢 看涨"
                elif timing < -0.3:
                    signal = "🔴 看跌"
                else:
                    signal = "🟡 中性"
                print(f"  信号解释: {signal}")

        except Exception as e:
            print(f"❌ 测试过程中发生错误: {e}")

def main():
    """主函数 - 支持命令行参数"""
    import argparse

    parser = argparse.ArgumentParser(description='增强指标快速测试工具')
    parser.add_argument('--symbol', '-s', type=str, help='单个标的测试 (例如: BTC/USDT)')
    parser.add_argument('--symbols', '-m', type=str, nargs='+', help='多个标的测试 (例如: BTC/USDT ETH/USDT)')
    parser.add_argument('--quick', '-q', action='store_true', help='快速测试模式 (BTC, ETH, BNB)')
    parser.add_argument('--no-save', action='store_true', help='不保存结果到文件')

    args = parser.parse_args()

    try:
        if args.symbol:
            # 单个标的测试
            asyncio.run(single_symbol_test(args.symbol))
        elif args.symbols:
            # 多个标的测试
            asyncio.run(quick_test(args.symbols, not args.no_save))
        elif args.quick:
            # 快速测试模式
            asyncio.run(quick_test(save_to_file=not args.no_save))
        else:
            # 默认展示帮助
            parser.print_help()
            print(f"\n示例用法:")
            print(f"  python run_enhanced_test.py -s BTC/USDT         # 单个标的详细测试")
            print(f"  python run_enhanced_test.py -m BTC/USDT ETH/USDT  # 多个标的测试")
            print(f"  python run_enhanced_test.py -q                  # 快速测试模式")

    except KeyboardInterrupt:
        print(f"\n⚠️ 测试被用户中断")
    except Exception as e:
        print(f"\n❌ 运行失败: {e}")

if __name__ == "__main__":
    main()