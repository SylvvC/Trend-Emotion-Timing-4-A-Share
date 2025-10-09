"""
测试信号修复效果 - 验证是否还会"买在山顶卖在谷底"
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import logging
from core.technical_indicators import TechnicalIndicators
from core.anchoring_mechanism import AnchoringMechanism
import matplotlib.pyplot as plt
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def simulate_price_reversal(n_bars=200):
    """
    模拟价格反转场景：上涨 → 山顶 → 下跌
    这是最容易触发"买在山顶"的场景
    """
    np.random.seed(42)

    # 阶段1: 上涨 (0-80)
    uptrend = 100 + np.cumsum(np.random.randn(80) * 0.5 + 0.3)

    # 阶段2: 山顶震荡 (80-100)
    peak = uptrend[-1] + np.random.randn(20) * 1.5

    # 阶段3: 下跌 (100-200)
    downtrend = peak[-1] + np.cumsum(np.random.randn(100) * 0.5 - 0.4)

    prices = np.concatenate([uptrend, peak, downtrend])

    # 生成高低价
    high = prices * (1 + np.abs(np.random.randn(n_bars)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_bars)) * 0.01)

    return prices, high, low


def test_old_vs_new_logic():
    """对比修复前后的信号差异"""
    logger.info("=" * 80)
    logger.info("测试场景：价格反转（上涨 → 山顶 → 下跌）")
    logger.info("=" * 80)

    # 生成测试数据
    prices, high, low = simulate_price_reversal(200)

    # 计算指标
    ti = TechnicalIndicators()
    am_old = AnchoringMechanism(max_anchor_hold_bars=9999)  # 旧逻辑：永不超时
    am_new = AnchoringMechanism(max_anchor_hold_bars=96)    # 新逻辑：96根K线超时

    trend_score = ti.calculate_trend_score(prices)
    emotion_index = ti.calculate_emotion_index(high, low, prices)

    # 旧逻辑
    anchored_trend_old = am_old.calculate_anchored_trend_score(trend_score, emotion_index)
    timing_old = anchored_trend_old - emotion_index

    # 新逻辑
    anchored_trend_new = am_new.calculate_anchored_trend_score(trend_score, emotion_index)
    timing_new = anchored_trend_new - emotion_index

    # 生成信号（原始阈值：timing > 1.0 买入）
    buy_signals_old = np.zeros(len(prices), dtype=bool)
    buy_signals_new = np.zeros(len(prices), dtype=bool)

    for i in range(1, len(prices)):
        # 旧逻辑信号
        if (timing_old[i] > 1.0 and timing_old[i-1] <= 1.0 and
            not np.isnan(timing_old[i])):
            buy_signals_old[i] = True

        # 新逻辑信号（增加方向确认）
        if (timing_new[i] > 1.0 and timing_new[i-1] <= 1.0 and
            not np.isnan(timing_new[i]) and
            anchored_trend_new[i] > 0 and trend_score[i] > 0):  # 方向确认
            buy_signals_new[i] = True

    # 统计信号
    buy_indices_old = np.where(buy_signals_old)[0]
    buy_indices_new = np.where(buy_signals_new)[0]

    logger.info(f"\n旧逻辑信号: {len(buy_indices_old)} 个")
    logger.info(f"新逻辑信号: {len(buy_indices_new)} 个")

    # 分析信号质量
    logger.info("\n--- 旧逻辑信号分析 ---")
    analyze_signal_quality(buy_indices_old, prices, trend_score, "旧逻辑")

    logger.info("\n--- 新逻辑信号分析 ---")
    analyze_signal_quality(buy_indices_new, prices, trend_score, "新逻辑")

    # 可视化
    visualize_comparison(prices, trend_score, emotion_index,
                        anchored_trend_old, timing_old, buy_signals_old,
                        anchored_trend_new, timing_new, buy_signals_new)

    return buy_indices_old, buy_indices_new


def analyze_signal_quality(buy_indices, prices, trend_score, label):
    """分析信号质量：是否在下跌时买入"""
    if len(buy_indices) == 0:
        logger.info(f"{label}: 无信号生成")
        return

    bad_signals = 0
    good_signals = 0

    for idx in buy_indices:
        if idx >= len(trend_score):
            continue

        price = prices[idx]
        trend = trend_score[idx]

        # 检查后续10根K线的走势
        future_return = 0
        if idx + 10 < len(prices):
            future_return = (prices[idx + 10] - price) / price * 100

        is_downtrend = trend < 0
        is_bad = is_downtrend or future_return < -2

        if is_bad:
            bad_signals += 1
            logger.warning(f"  [{idx}] 价格:{price:.2f}, 趋势:{trend:.3f}, "
                          f"后续收益:{future_return:.2f}% {'❌ 下跌趋势买入' if is_downtrend else '❌ 买后亏损'}")
        else:
            good_signals += 1
            logger.info(f"  [{idx}] 价格:{price:.2f}, 趋势:{trend:.3f}, "
                       f"后续收益:{future_return:.2f}% ✓")

    logger.info(f"\n{label}统计: 好信号{good_signals}个, 坏信号{bad_signals}个, "
               f"准确率:{good_signals/(good_signals+bad_signals)*100:.1f}%")


def visualize_comparison(prices, trend_score, emotion_index,
                        anchored_old, timing_old, buy_old,
                        anchored_new, timing_new, buy_new):
    """可视化对比图"""
    fig, axes = plt.subplots(5, 1, figsize=(16, 14))

    # 子图1: 价格 + 信号
    axes[0].plot(prices, label='Price', color='black', linewidth=1)
    axes[0].axvline(x=80, color='red', linestyle='--', alpha=0.5, label='Peak Start')
    axes[0].axvline(x=100, color='orange', linestyle='--', alpha=0.5, label='Downtrend Start')

    old_buy_idx = np.where(buy_old)[0]
    new_buy_idx = np.where(buy_new)[0]

    if len(old_buy_idx) > 0:
        axes[0].scatter(old_buy_idx, prices[old_buy_idx],
                       marker='x', color='red', s=100, label='Old Logic Buy', zorder=5)
    if len(new_buy_idx) > 0:
        axes[0].scatter(new_buy_idx, prices[new_buy_idx],
                       marker='^', color='green', s=100, label='New Logic Buy', zorder=5)

    axes[0].set_title('Price with Buy Signals', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Price')
    axes[0].legend(loc='upper left')
    axes[0].grid(True, alpha=0.3)

    # 子图2: Trend Score
    axes[1].plot(trend_score, label='Trend Score', color='blue', linewidth=1)
    axes[1].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[1].axvline(x=80, color='red', linestyle='--', alpha=0.3)
    axes[1].axvline(x=100, color='orange', linestyle='--', alpha=0.3)
    axes[1].set_title('Trend Score', fontsize=12, fontweight='bold')
    axes[1].set_ylabel('Score')
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # 子图3: Anchored Trend 对比
    axes[2].plot(anchored_old, label='Anchored Trend (Old)', color='red', linewidth=1, alpha=0.7)
    axes[2].plot(anchored_new, label='Anchored Trend (New + Expiry)', color='green', linewidth=1, alpha=0.7)
    axes[2].plot(trend_score, label='Current Trend', color='blue', linestyle=':', linewidth=1, alpha=0.5)
    axes[2].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[2].axvline(x=80, color='red', linestyle='--', alpha=0.3)
    axes[2].axvline(x=100, color='orange', linestyle='--', alpha=0.3)
    axes[2].set_title('Anchored Trend Comparison', fontsize=12, fontweight='bold')
    axes[2].set_ylabel('Trend')
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    # 子图4: Timing Indicator 对比
    axes[3].plot(timing_old, label='Timing (Old Logic)', color='red', linewidth=1, alpha=0.7)
    axes[3].plot(timing_new, label='Timing (New Logic)', color='green', linewidth=1, alpha=0.7)
    axes[3].axhline(y=1.0, color='green', linestyle=':', alpha=0.5, label='Buy Threshold')
    axes[3].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[3].axvline(x=80, color='red', linestyle='--', alpha=0.3)
    axes[3].axvline(x=100, color='orange', linestyle='--', alpha=0.3)

    if len(old_buy_idx) > 0:
        axes[3].scatter(old_buy_idx, timing_old[old_buy_idx],
                       marker='x', color='red', s=100, zorder=5)
    if len(new_buy_idx) > 0:
        axes[3].scatter(new_buy_idx, timing_new[new_buy_idx],
                       marker='^', color='green', s=100, zorder=5)

    axes[3].set_title('Timing Indicator Comparison', fontsize=12, fontweight='bold')
    axes[3].set_ylabel('Timing')
    axes[3].legend()
    axes[3].grid(True, alpha=0.3)

    # 子图5: Emotion Index
    axes[4].plot(emotion_index, label='Emotion Index', color='orange', linewidth=1)
    axes[4].axhline(y=0, color='black', linestyle='--', alpha=0.5)
    axes[4].axvline(x=80, color='red', linestyle='--', alpha=0.3)
    axes[4].axvline(x=100, color='orange', linestyle='--', alpha=0.3)
    axes[4].set_title('Emotion Index', fontsize=12, fontweight='bold')
    axes[4].set_ylabel('Emotion')
    axes[4].set_xlabel('Bar Index')
    axes[4].legend()
    axes[4].grid(True, alpha=0.3)

    plt.tight_layout()

    # 保存图表
    output_path = os.path.join(os.path.dirname(__file__), 'signal_fix_test.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    logger.info(f"\n✓ 对比图表已保存: {output_path}")

    plt.close()


def test_multiple_scenarios():
    """测试多种场景"""
    logger.info("\n" + "=" * 80)
    logger.info("多场景测试")
    logger.info("=" * 80)

    scenarios = [
        ("上涨趋势", lambda: simulate_uptrend(150)),
        ("下跌趋势", lambda: simulate_downtrend(150)),
        ("震荡市", lambda: simulate_sideways(150)),
        ("价格反转", lambda: simulate_price_reversal(200)),
    ]

    results = {}

    for name, generate_func in scenarios:
        logger.info(f"\n--- 测试场景: {name} ---")
        prices, high, low = generate_func()

        ti = TechnicalIndicators()
        am = AnchoringMechanism(max_anchor_hold_bars=96)

        trend_score = ti.calculate_trend_score(prices)
        emotion_index = ti.calculate_emotion_index(high, low, prices)
        anchored_trend = am.calculate_anchored_trend_score(trend_score, emotion_index)
        timing = anchored_trend - emotion_index

        # 统计信号
        buy_count = np.sum((timing > 1.0) & (anchored_trend > 0) & (trend_score > 0))
        sell_count = np.sum((timing < -1.0) & (anchored_trend < 0) & (trend_score < 0))

        results[name] = {'buy': buy_count, 'sell': sell_count}
        logger.info(f"  买入信号: {buy_count}, 卖出信号: {sell_count}")

    return results


def simulate_uptrend(n_bars):
    """模拟上涨趋势"""
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(n_bars) * 0.5 + 0.2)
    high = prices * (1 + np.abs(np.random.randn(n_bars)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_bars)) * 0.01)
    return prices, high, low


def simulate_downtrend(n_bars):
    """模拟下跌趋势"""
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(n_bars) * 0.5 - 0.2)
    high = prices * (1 + np.abs(np.random.randn(n_bars)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_bars)) * 0.01)
    return prices, high, low


def simulate_sideways(n_bars):
    """模拟震荡市"""
    np.random.seed(42)
    prices = 100 + np.random.randn(n_bars) * 2
    high = prices * (1 + np.abs(np.random.randn(n_bars)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_bars)) * 0.01)
    return prices, high, low


def main():
    """运行所有测试"""
    logger.info("=" * 80)
    logger.info("信号修复效果测试")
    logger.info("=" * 80)

    try:
        # 主测试：价格反转场景
        test_old_vs_new_logic()

        # 多场景测试
        test_multiple_scenarios()

        logger.info("\n" + "=" * 80)
        logger.info("✓ 所有测试完成")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"✗ 测试失败: {e}", exc_info=True)


if __name__ == "__main__":
    main()
