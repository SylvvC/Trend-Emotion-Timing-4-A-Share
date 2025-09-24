"""
Enhanced Indicators Demo
演示如何使用增强指标开关功能
"""

import asyncio
import logging
import sys
import os
import numpy as np

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from core.technical_indicators import TechnicalIndicators
    logger.info("✓ TechnicalIndicators imported successfully")
except ImportError as e:
    logger.error(f"✗ Failed to import TechnicalIndicators: {e}")
    sys.exit(1)

try:
    from core.data_processor import CryptoDataProcessor
    logger.info("✓ CryptoDataProcessor imported successfully")
    PROCESSOR_AVAILABLE = True
except ImportError as e:
    logger.warning(f"⚠ CryptoDataProcessor not available: {e}")
    logger.info("Will use mock data for demonstration")
    PROCESSOR_AVAILABLE = False

def generate_mock_ohlcv_data(days=600):
    """生成模拟OHLCV数据用于演示 - 确保有足够数据点"""
    np.random.seed(42)  # 确保可重复性

    # 生成趋势性价格数据（确保有足够的数据点用于所有指标）
    base_price = 50000
    returns = np.random.normal(0.001, 0.02, days)  # 轻微上涨趋势
    prices = [base_price]

    for ret in returns:
        prices.append(prices[-1] * (1 + ret))

    prices = np.array(prices[1:])

    # 生成OHLC数据
    high = prices * (1 + np.random.uniform(0.005, 0.025, days))
    low = prices * (1 - np.random.uniform(0.005, 0.025, days))
    open_prices = np.roll(prices, 1)
    open_prices[0] = prices[0] * 0.999
    close = prices
    volume = np.random.uniform(1000, 5000, days)

    returns_array = np.diff(np.log(close))
    # 确保returns数组长度正确
    returns_padded = np.concatenate([[0], returns_array])  # 在开头添加一个0

    return {
        'open': open_prices,
        'high': high,
        'low': low,
        'close': close,
        'volume': volume,
        'returns': returns_padded,
        'volatility': np.full(days, 0.02)  # 模拟波动率
    }

def generate_mock_enhanced_data():
    """生成模拟增强数据用于演示"""
    # 模拟OI数据 - 与OHLCV数据点匹配
    oi_count = 600
    oi_data = {
        'timestamps': np.arange(oi_count) * 86400000,  # 时间戳
        'values': np.random.uniform(1e9, 5e9, oi_count),  # 10亿到50亿的OI
        'count': oi_count
    }

    # 模拟清算数据 - 足够的数据点
    liq_count = 600
    liquidation_data = {
        'long': {
            'timestamps': np.arange(liq_count) * 86400000,
            'values': np.random.uniform(10000, 100000, liq_count)
        },
        'short': {
            'timestamps': np.arange(liq_count) * 86400000,
            'values': np.random.uniform(5000, 80000, liq_count)
        },
        'cascades': [],
        'timestamps': np.arange(liq_count) * 86400000,
        'total_long': 50000000,  # 5000万
        'total_short': 30000000  # 3000万
    }

    # 模拟订单流数据 - 足够的数据点
    flow_count = 600
    order_flow_data = {
        'depth_0': {
            'timestamps': np.arange(flow_count),
            'buy_volume': np.random.uniform(100, 1000, flow_count),
            'sell_volume': np.random.uniform(100, 1000, flow_count),
            'pressure': np.random.uniform(-0.5, 0.5, flow_count)
        },
        'depth_1': {
            'timestamps': np.arange(flow_count),
            'buy_volume': np.random.uniform(200, 2000, flow_count),
            'sell_volume': np.random.uniform(200, 2000, flow_count),
            'pressure': np.random.uniform(-0.3, 0.3, flow_count)
        },
        'depth_2': {
            'timestamps': np.arange(flow_count),
            'buy_volume': np.random.uniform(500, 5000, flow_count),
            'sell_volume': np.random.uniform(500, 5000, flow_count),
            'pressure': np.random.uniform(-0.2, 0.2, flow_count)
        },
        'timestamps': np.arange(flow_count),
        'current_prices': np.random.uniform(49000, 51000, flow_count)
    }

    return {
        'ohlcv': generate_mock_ohlcv_data(),
        'oi': oi_data,
        'liquidation': liquidation_data,
        'order_flow': order_flow_data,
        'symbol': 'BTC/USDT',
        'binance_symbol': 'BTCUSDT',
        'timeframe': '1d',
        'days': 600,
        'enhanced_enabled': True
    }

def safe_display_value(value, name="Value"):
    """安全显示数值，处理NaN和异常值"""
    if np.isnan(value):
        return f"{name}: NaN (数据不足或计算错误)"
    elif np.isinf(value):
        return f"{name}: Infinity (计算溢出)"
    else:
        return f"{name}: {value:.3f}"

async def demo_standard_indicators():
    """演示标准指标（增强功能关闭）"""
    logger.info("=== 标准指标演示 (增强功能关闭) ===")

    # 创建标准指标计算器 (默认关闭增强功能)
    indicators = TechnicalIndicators(enable_enhanced_indicators=False)

    if PROCESSOR_AVAILABLE:
        try:
            async with CryptoDataProcessor() as processor:
                # 获取标准数据
                enhanced_data = await processor.fetch_enhanced_data_for_indicators(
                    symbol="BTC/USDT",
                    timeframe="1d",
                    days=600,  # 足够的数据点
                    enable_enhanced=False  # 关闭增强数据获取
                )
                ohlcv = enhanced_data['ohlcv']
        except Exception as e:
            logger.warning(f"数据获取失败: {e}，使用模拟数据")
            ohlcv = generate_mock_ohlcv_data()
    else:
        # 使用模拟数据
        logger.info("使用模拟数据进行演示")
        ohlcv = generate_mock_ohlcv_data()  # 默认600天数据

    if len(ohlcv['close']) > 0:
        # 计算标准TET指标
        trend_score = indicators.calculate_trend_score(ohlcv['close'])
        emotion_index = indicators.calculate_emotion_index(
            ohlcv['high'], ohlcv['low'], ohlcv['close']
        )

        logger.info(safe_display_value(trend_score[-1], "标准趋势评分 (最新)"))
        logger.info(safe_display_value(emotion_index[-1], "标准情绪指数 (最新)"))
        logger.info("✓ 标准指标正常工作，无增强数据依赖")
    else:
        logger.warning("未获取到OHLCV数据")

async def demo_enhanced_indicators():
    """演示增强指标（增强功能开启）"""
    logger.info("\n=== 增强指标演示 (增强功能开启) ===")

    # 创建增强指标计算器 (开启增强功能)
    indicators = TechnicalIndicators(enable_enhanced_indicators=True)

    if PROCESSOR_AVAILABLE:
        try:
            async with CryptoDataProcessor() as processor:
                # 获取增强数据
                enhanced_data = await processor.fetch_enhanced_data_for_indicators(
                    symbol="BTC/USDT",
                    timeframe="1d",
                    days=600,  # 足够的数据点
                    enable_enhanced=True  # 开启增强数据获取
                )
        except Exception as e:
            logger.warning(f"增强数据获取失败: {e}，使用模拟数据")
            enhanced_data = generate_mock_enhanced_data()
    else:
        # 使用模拟数据
        logger.info("使用模拟增强数据进行演示")
        enhanced_data = generate_mock_enhanced_data()

    ohlcv = enhanced_data['ohlcv']
    oi_data = enhanced_data['oi']
    liquidation_data = enhanced_data['liquidation']
    order_flow_data = enhanced_data['order_flow']

    if len(ohlcv['close']) > 0:
        # 计算增强TET指标
        if len(oi_data['values']) > 0:
            enhanced_trend_score = indicators.calculate_enhanced_trend_score(
                ohlcv['close'], oi_data['values']
            )
            logger.info(safe_display_value(enhanced_trend_score[-1], "增强趋势评分 (最新)"))
        else:
            logger.warning("OI数据不可用，使用标准趋势评分")
            enhanced_trend_score = indicators.calculate_enhanced_trend_score(ohlcv['close'])
            logger.info(safe_display_value(enhanced_trend_score[-1], "增强趋势评分 (无OI，最新)"))

        # 准备增强情绪指数数据
        order_flow_formatted = None
        liquidation_formatted = None

        if len(order_flow_data.get('depth_0', {}).get('pressure', [])) > 0:
            order_flow_formatted = {
                'buy_volume': order_flow_data['depth_0']['buy_volume'],
                'sell_volume': order_flow_data['depth_0']['sell_volume'],
                'bid_depth': order_flow_data['depth_0']['buy_volume'],  # 简化示例
                'ask_depth': order_flow_data['depth_0']['sell_volume']
            }
            logger.info("✓ 订单流数据可用")
        else:
            logger.warning("订单流数据不可用")

        if liquidation_data['total_long'] + liquidation_data['total_short'] > 0:
            liquidation_formatted = {
                'long_liquidations': liquidation_data['long']['values'],
                'short_liquidations': liquidation_data['short']['values']
            }
            logger.info("✓ 清算数据可用")
        else:
            logger.warning("清算数据不可用")

        # 计算增强情绪指数
        enhanced_emotion_index = indicators.calculate_enhanced_emotion_index(
            ohlcv['high'], ohlcv['low'], ohlcv['close'],
            order_flow_data=order_flow_formatted,
            liquidation_data=liquidation_formatted
        )

        logger.info(safe_display_value(enhanced_emotion_index[-1], "增强情绪指数 (最新)"))
        logger.info("✓ 增强指标计算完成")
    else:
        logger.warning("未获取到OHLCV数据")

async def demo_switch_comparison():
    """演示开关对比效果"""
    logger.info("\n=== 开关对比演示 ===")

    # 标准指标
    standard_indicators = TechnicalIndicators(enable_enhanced_indicators=False)
    # 增强指标
    enhanced_indicators = TechnicalIndicators(enable_enhanced_indicators=True)

    # 使用模拟数据进行对比（确保一致性和足够的数据点）
    logger.info("使用模拟数据进行开关对比演示")
    ohlcv = generate_mock_ohlcv_data(days=600)  # 足够的数据点

    if len(ohlcv['close']) > 0:
        # 标准计算
        standard_trend = standard_indicators.calculate_trend_score(ohlcv['close'])
        standard_emotion = standard_indicators.calculate_emotion_index(
            ohlcv['high'], ohlcv['low'], ohlcv['close']
        )

        # 增强计算（无增强数据，应该回退到标准逻辑）
        enhanced_trend = enhanced_indicators.calculate_enhanced_trend_score(ohlcv['close'])
        enhanced_emotion = enhanced_indicators.calculate_enhanced_emotion_index(
            ohlcv['high'], ohlcv['low'], ohlcv['close']
        )

        logger.info("对比结果:")
        logger.info(f"标准趋势评分: {safe_display_value(standard_trend[-1], '')} vs 增强趋势评分: {safe_display_value(enhanced_trend[-1], '')}")
        logger.info(f"标准情绪指数: {safe_display_value(standard_emotion[-1], '')} vs 增强情绪指数: {safe_display_value(enhanced_emotion[-1], '')}")

        # 检查是否一致（无增强数据时应该一致）
        if not (np.isnan(standard_trend[-1]) or np.isnan(enhanced_trend[-1]) or
                np.isnan(standard_emotion[-1]) or np.isnan(enhanced_emotion[-1])):
            trend_diff = abs(standard_trend[-1] - enhanced_trend[-1])
            emotion_diff = abs(standard_emotion[-1] - enhanced_emotion[-1])

            if trend_diff < 0.001 and emotion_diff < 0.001:
                logger.info("✓ 无增强数据时，增强指标正确回退到标准逻辑")
            else:
                logger.warning(f"⚠ 回退逻辑可能有问题: 趋势差异{trend_diff:.6f}, 情绪差异{emotion_diff:.6f}")
        else:
            logger.info("⚠ 存在NaN值，无法进行数值比较，这可能表明需要更多数据或参数调整")

async def main():
    """主函数"""
    logger.info("增强指标开关功能演示")
    logger.info("默认情况下，增强功能是关闭的，需要显式开启")

    try:
        # 演示标准指标
        await demo_standard_indicators()

        # 演示增强指标
        await demo_enhanced_indicators()

        # 演示开关对比
        await demo_switch_comparison()

        logger.info("\n=== 总结 ===")
        logger.info("1. 默认情况下 TechnicalIndicators(enable_enhanced_indicators=False)")
        logger.info("2. 增强数据获取默认关闭 fetch_enhanced_data_for_indicators(enable_enhanced=False)")
        logger.info("3. 开启增强功能需要同时:")
        logger.info("   - TechnicalIndicators(enable_enhanced_indicators=True)")
        logger.info("   - fetch_enhanced_data_for_indicators(enable_enhanced=True)")
        logger.info("4. 增强功能关闭时，系统自动回退到标准TET框架")
        logger.info("5. 所有增强指标方法内置开关检查，确保安全性")

    except Exception as e:
        logger.error(f"演示过程中发生错误: {e}")
        logger.info("这是正常的，可能是因为独立数据服务未运行")
        logger.info("标准指标功能仍然正常工作")

if __name__ == "__main__":
    asyncio.run(main())