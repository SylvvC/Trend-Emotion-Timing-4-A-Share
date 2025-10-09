"""
测试技术指标计算 - 验证币圈周期调整
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import logging
from core.technical_indicators import TechnicalIndicators
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def generate_test_data(n_bars=600, volatility=0.02, trend=0.0001):
    """
    生成模拟的加密货币价格数据

    Args:
        n_bars: K线数量
        volatility: 波动率
        trend: 趋势系数（正数=上涨，负数=下跌）
    """
    np.random.seed(42)

    # 生成带趋势的随机游走
    returns = np.random.randn(n_bars) * volatility + trend
    prices = 100 * np.exp(np.cumsum(returns))

    # 生成高低价
    high = prices * (1 + np.abs(np.random.randn(n_bars)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_bars)) * 0.01)

    # 生成时间戳（15分钟K线）
    end_time = datetime.now()
    timestamps = [end_time - timedelta(minutes=15*i) for i in range(n_bars)]
    timestamps.reverse()

    return pd.DataFrame({
        'timestamp': timestamps,
        'open': prices,
        'high': high,
        'low': low,
        'close': prices,
        'volume': np.random.uniform(1000, 10000, n_bars)
    })


def test_basic_indicators():
    """测试基础指标计算"""
    logger.info("=" * 60)
    logger.info("测试1: 基础指标计算")
    logger.info("=" * 60)

    # 生成测试数据
    df = generate_test_data(n_bars=600)
    logger.info(f"生成测试数据: {len(df)} 根K线")

    # 初始化指标计算器
    ti = TechnicalIndicators(enable_enhanced_indicators=False)

    # 测试趋势指标
    logger.info("\n--- 趋势指标测试 ---")
    trend_score = ti.calculate_trend_score(df['close'].values)

    valid_count = np.sum(~np.isnan(trend_score))
    logger.info(f"趋势得分: {valid_count}/{len(trend_score)} 个有效值")
    logger.info(f"趋势得分范围: [{np.nanmin(trend_score):.3f}, {np.nanmax(trend_score):.3f}]")
    logger.info(f"趋势得分均值: {np.nanmean(trend_score):.3f}")
    logger.info(f"最新趋势得分: {trend_score[-1]:.3f}")

    # 测试情绪指标
    logger.info("\n--- 情绪指标测试 ---")
    emotion_index = ti.calculate_emotion_index(
        df['high'].values,
        df['low'].values,
        df['close'].values
    )

    valid_count = np.sum(~np.isnan(emotion_index))
    logger.info(f"情绪指数: {valid_count}/{len(emotion_index)} 个有效值")
    logger.info(f"情绪指数范围: [{np.nanmin(emotion_index):.3f}, {np.nanmax(emotion_index):.3f}]")
    logger.info(f"情绪指数均值: {np.nanmean(emotion_index):.3f}")
    logger.info(f"最新情绪指数: {emotion_index[-1]:.3f}")

    return df, trend_score, emotion_index


def test_linear_regression_periods():
    """测试线性回归周期设置"""
    logger.info("\n" + "=" * 60)
    logger.info("测试2: 线性回归周期验证")
    logger.info("=" * 60)

    ti = TechnicalIndicators()

    logger.info(f"\n当前LR周期设置 (K线数):")
    for i, period in enumerate(ti.lr_periods, 1):
        hours = period * 0.25  # 15分钟 = 0.25小时
        days = hours / 24
        logger.info(f"  {i:2d}. {period:4d} bars = {hours:6.1f}h = {days:4.1f}天")

    max_period = max(ti.lr_periods)
    logger.info(f"\n最长周期: {max_period} 根K线")
    logger.info(f"数据需求: {max_period * 15 / 60 / 24:.1f} 天的15分钟数据")

    # 验证覆盖范围
    min_period = min(ti.lr_periods)
    ratio = max_period / min_period
    logger.info(f"\n时间尺度范围: {ratio:.1f}倍 (最短到最长)")
    logger.info(f"✓ 论文建议: 10-20倍" if 10 <= ratio <= 20 else f"⚠ 论文建议: 10-20倍")


def test_data_requirements():
    """测试不同数据量的表现"""
    logger.info("\n" + "=" * 60)
    logger.info("测试3: 数据量需求测试")
    logger.info("=" * 60)

    ti = TechnicalIndicators()

    # 测试不同数据量
    test_cases = [
        (480, "最小数据量"),
        (550, "你的实际数据量"),
        (600, "推荐数据量"),
        (1000, "充足数据量")
    ]

    for n_bars, description in test_cases:
        logger.info(f"\n--- {description}: {n_bars} 根K线 ({n_bars * 15 / 60 / 24:.1f}天) ---")

        df = generate_test_data(n_bars=n_bars)

        try:
            trend_score = ti.calculate_trend_score(df['close'].values)
            valid_count = np.sum(~np.isnan(trend_score))
            valid_ratio = valid_count / len(trend_score) * 100

            logger.info(f"✓ 趋势得分计算成功")
            logger.info(f"  有效值: {valid_count}/{len(trend_score)} ({valid_ratio:.1f}%)")

            emotion_index = ti.calculate_emotion_index(
                df['high'].values,
                df['low'].values,
                df['close'].values
            )
            valid_count = np.sum(~np.isnan(emotion_index))
            valid_ratio = valid_count / len(emotion_index) * 100

            logger.info(f"✓ 情绪指数计算成功")
            logger.info(f"  有效值: {valid_count}/{len(emotion_index)} ({valid_ratio:.1f}%)")

        except Exception as e:
            logger.error(f"✗ 计算失败: {e}")


def test_signal_generation():
    """测试信号生成"""
    logger.info("\n" + "=" * 60)
    logger.info("测试4: 信号生成测试")
    logger.info("=" * 60)

    # 生成上涨趋势数据
    df_bull = generate_test_data(n_bars=600, trend=0.001)
    # 生成下跌趋势数据
    df_bear = generate_test_data(n_bars=600, trend=-0.001)

    ti = TechnicalIndicators()

    # 测试牛市信号
    logger.info("\n--- 牛市趋势数据 ---")
    trend_bull = ti.calculate_trend_score(df_bull['close'].values)
    emotion_bull = ti.calculate_emotion_index(
        df_bull['high'].values,
        df_bull['low'].values,
        df_bull['close'].values
    )

    # 取最后100个有效值
    valid_mask = ~(np.isnan(trend_bull) | np.isnan(emotion_bull))
    last_100 = valid_mask[-100:]

    avg_trend = np.nanmean(trend_bull[-100:])
    avg_emotion = np.nanmean(emotion_bull[-100:])

    logger.info(f"平均趋势得分: {avg_trend:.3f} {'(看涨✓)' if avg_trend > 0 else '(看跌)'}")
    logger.info(f"平均情绪指数: {avg_emotion:.3f}")

    # 测试熊市信号
    logger.info("\n--- 熊市趋势数据 ---")
    trend_bear = ti.calculate_trend_score(df_bear['close'].values)
    emotion_bear = ti.calculate_emotion_index(
        df_bear['high'].values,
        df_bear['low'].values,
        df_bear['close'].values
    )

    avg_trend = np.nanmean(trend_bear[-100:])
    avg_emotion = np.nanmean(emotion_bear[-100:])

    logger.info(f"平均趋势得分: {avg_trend:.3f} {'(看跌✓)' if avg_trend < 0 else '(看涨)'}")
    logger.info(f"平均情绪指数: {avg_emotion:.3f}")


def test_performance():
    """测试计算性能"""
    logger.info("\n" + "=" * 60)
    logger.info("测试5: 性能测试")
    logger.info("=" * 60)

    import time

    df = generate_test_data(n_bars=600)
    ti = TechnicalIndicators()

    # 测试趋势指标性能
    logger.info("\n--- 趋势指标计算性能 ---")
    start = time.time()
    for _ in range(10):
        trend_score = ti.calculate_trend_score(df['close'].values)
    elapsed = time.time() - start
    logger.info(f"10次计算耗时: {elapsed:.3f}秒")
    logger.info(f"平均单次: {elapsed / 10 * 1000:.1f}毫秒")

    # 测试情绪指标性能
    logger.info("\n--- 情绪指标计算性能 ---")
    start = time.time()
    for _ in range(10):
        emotion_index = ti.calculate_emotion_index(
            df['high'].values,
            df['low'].values,
            df['close'].values
        )
    elapsed = time.time() - start
    logger.info(f"10次计算耗时: {elapsed:.3f}秒")
    logger.info(f"平均单次: {elapsed / 10 * 1000:.1f}毫秒")


def visualize_results():
    """可视化测试结果"""
    logger.info("\n" + "=" * 60)
    logger.info("测试6: 结果可视化")
    logger.info("=" * 60)

    # 生成测试数据
    df = generate_test_data(n_bars=600, trend=0.0005)
    ti = TechnicalIndicators()

    # 计算指标
    trend_score = ti.calculate_trend_score(df['close'].values)
    emotion_index = ti.calculate_emotion_index(
        df['high'].values,
        df['low'].values,
        df['close'].values
    )

    # 计算Timing Score（核心指标：趋势 - 情绪）
    # 论文公式：Timing Indicator = Trend Score - Emotion Index
    # 逻辑：上涨趋势+超卖 = 买入时机；下跌趋势+超买 = 卖出时机
    timing_score = trend_score - emotion_index

    # 生成交易信号（突破阈值 ±1.0）
    # 只在突破时刻标记信号，避免重复标记
    buy_signals = (timing_score > 0.8) & (np.roll(timing_score, 1) <= 0.8)
    sell_signals = (timing_score < -0.8) & (np.roll(timing_score, 1) >= -0.8)

    # 创建图表（4个子图）
    fig, axes = plt.subplots(4, 1, figsize=(14, 12))

    # 子图1: 价格 + 交易信号
    axes[0].plot(df['close'].values, label='Close Price', linewidth=1, color='black')

    # 标记买入信号（绿色向上箭头）
    buy_indices = np.where(buy_signals)[0]
    if len(buy_indices) > 0:
        axes[0].scatter(buy_indices, df['close'].values[buy_indices],
                       marker='^', color='green', s=100, label='Buy Signal', zorder=5)

    # 标记卖出信号（红色向下箭头）
    sell_indices = np.where(sell_signals)[0]
    if len(sell_indices) > 0:
        axes[0].scatter(sell_indices, df['close'].values[sell_indices],
                       marker='v', color='red', s=100, label='Sell Signal', zorder=5)

    axes[0].set_title('Price Chart with Trading Signals', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Price')
    axes[0].legend(loc='upper left')
    axes[0].grid(True, alpha=0.3)

    # 子图2: 趋势得分
    axes[1].plot(trend_score, label='Trend Score', color='blue', linewidth=1)
    axes[1].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[1].fill_between(range(len(trend_score)), trend_score, 0,
                         where=(trend_score > 0), color='green', alpha=0.3, label='Bullish')
    axes[1].fill_between(range(len(trend_score)), trend_score, 0,
                         where=(trend_score < 0), color='red', alpha=0.3, label='Bearish')
    axes[1].set_title('Trend Score (40 Indicators)', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Score')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # 子图3: 情绪指数
    axes[2].plot(emotion_index, label='Emotion Index', color='orange', linewidth=1)
    axes[2].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[2].axhline(y=0.5, color='red', linestyle=':', alpha=0.5, label='Overbought')
    axes[2].axhline(y=-0.5, color='green', linestyle=':', alpha=0.5, label='Oversold')
    axes[2].fill_between(range(len(emotion_index)), emotion_index, 0,
                         where=(emotion_index > 0), color='orange', alpha=0.3)
    axes[2].fill_between(range(len(emotion_index)), emotion_index, 0,
                         where=(emotion_index < 0), color='blue', alpha=0.3)
    axes[2].set_title('Emotion Index (12 Oscillators)', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Index')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    # 子图4: Timing Score（核心交易信号）
    axes[3].plot(timing_score, label='Timing Score (Trend - Emotion)', color='purple', linewidth=1.5)
    axes[3].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[3].axhline(y=0.3, color='green', linestyle=':', alpha=0.5, label='Buy Threshold (+0.3)')
    axes[3].axhline(y=-0.3, color='red', linestyle=':', alpha=0.5, label='Sell Threshold (-0.3)')

    # 填充买入/卖出区域
    axes[3].fill_between(range(len(timing_score)), timing_score, 0.3,
                         where=(timing_score > 0.3), color='green', alpha=0.3, label='Buy Zone (Uptrend+Oversold)')
    axes[3].fill_between(range(len(timing_score)), timing_score, -0.3,
                         where=(timing_score < -0.3), color='red', alpha=0.3, label='Sell Zone (Downtrend+Overbought)')

    # 标记交易信号点
    if len(buy_indices) > 0:
        axes[3].scatter(buy_indices, timing_score[buy_indices],
                       marker='^', color='green', s=100, zorder=5, edgecolors='darkgreen', linewidths=2)
    if len(sell_indices) > 0:
        axes[3].scatter(sell_indices, timing_score[sell_indices],
                       marker='v', color='red', s=100, zorder=5, edgecolors='darkred', linewidths=2)

    axes[3].set_title('Timing Indicator = Trend - Emotion (Dr. Oliver Reiss)', fontsize=12, fontweight='bold')
    axes[3].set_ylabel('Timing Score')
    axes[3].set_xlabel('Bar Index')
    axes[3].legend(loc='upper left', fontsize=8)
    axes[3].grid(True, alpha=0.3)

    plt.tight_layout()

    # 保存图表
    output_path = os.path.join(os.path.dirname(__file__), 'test_results.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"✓ 图表已保存: {output_path}")

    # 输出统计信息
    logger.info("\n--- Timing Score 统计 ---")
    valid_timing = timing_score[~np.isnan(timing_score)]
    if len(valid_timing) > 0:
        logger.info(f"Timing Score 范围: [{np.min(valid_timing):.3f}, {np.max(valid_timing):.3f}]")
        logger.info(f"Timing Score 均值: {np.mean(valid_timing):.3f}")
        logger.info(f"Timing Score 标准差: {np.std(valid_timing):.3f}")

    logger.info("\n--- 交易信号统计 ---")
    logger.info(f"买入信号数量: {len(buy_indices)}")
    logger.info(f"卖出信号数量: {len(sell_indices)}")
    logger.info(f"总信号数量: {len(buy_indices) + len(sell_indices)}")

    if len(buy_indices) > 0:
        logger.info(f"买入信号位置: {buy_indices[:5].tolist()}..." if len(buy_indices) > 5 else f"买入信号位置: {buy_indices.tolist()}")
    if len(sell_indices) > 0:
        logger.info(f"卖出信号位置: {sell_indices[:5].tolist()}..." if len(sell_indices) > 5 else f"卖出信号位置: {sell_indices.tolist()}")

    plt.close()


def main():
    """运行所有测试"""
    logger.info("=" * 60)
    logger.info("技术指标测试 - 币圈周期适配验证")
    logger.info("=" * 60)

    try:
        # 测试1: 基础指标
        test_basic_indicators()

        # 测试2: LR周期
        test_linear_regression_periods()

        # 测试3: 数据需求
        test_data_requirements()

        # 测试4: 信号生成
        test_signal_generation()

        # 测试5: 性能测试
        test_performance()

        # 测试6: 可视化
        visualize_results()

        logger.info("\n" + "=" * 60)
        logger.info("✓ 所有测试完成")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"✗ 测试失败: {e}", exc_info=True)


if __name__ == "__main__":
    main()
