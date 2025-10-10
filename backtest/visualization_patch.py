"""
可视化功能补丁 - 添加到 test_indicators.py 中的函数

将此函数添加到 backtest_multiple_symbols 函数之后，main 函数之前
"""

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from typing import Dict
import logging

logger = logging.getLogger(__name__)


def generate_backtest_charts(result: Dict, symbol: str, buy_threshold: float = 0.8,
                             sell_threshold: float = -0.8, output_prefix: str = None) -> str:
    """
    生成回测图表

    Args:
        result: 回测结果字典
        symbol: 标的名称
        buy_threshold: 买入阈值
        sell_threshold: 卖出阈值
        output_prefix: 输出文件前缀（不含扩展名）

    Returns:
        保存的图片文件路径
    """
    if output_prefix is None:
        output_prefix = f"backtest_{symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    output_file = f"{output_prefix}.png"

    try:
        df = result['df']
        timing_score = result['timing_score']
        trend_score = result['trend_score']
        emotion_index = result['emotion_index']
        signals = result['signals']
        trades = result['trades']

        # 创建图表（5个子图）
        fig, axes = plt.subplots(5, 1, figsize=(16, 14))
        fig.suptitle(f'{symbol} - 回测分析报告', fontsize=16, fontweight='bold')

        # 子图1: 价格 + 交易信号
        ax1 = axes[0]
        ax1.plot(df.index, df['close'], label='价格', linewidth=1.5, color='black', alpha=0.8)

        # 标记买入信号
        buy_signals = [s for s in signals if s['type'] == 'BUY']
        if buy_signals:
            buy_times = [s['timestamp'] for s in buy_signals]
            buy_prices = [s['price'] for s in buy_signals]
            ax1.scatter(buy_times, buy_prices, marker='^', color='green', s=150,
                       label=f'买入信号 ({len(buy_signals)})', zorder=5, edgecolors='darkgreen', linewidths=2)

        # 标记卖出信号
        sell_signals = [s for s in signals if s['type'] == 'SELL']
        if sell_signals:
            sell_times = [s['timestamp'] for s in sell_signals]
            sell_prices = [s['price'] for s in sell_signals]
            ax1.scatter(sell_times, sell_prices, marker='v', color='red', s=150,
                       label=f'卖出信号 ({len(sell_signals)})', zorder=5, edgecolors='darkred', linewidths=2)

        # 标记交易区间
        for trade in trades:
            entry_time = pd.to_datetime(trade['entry_time'])
            exit_time = pd.to_datetime(trade['exit_time'])
            color = 'green' if trade['pnl'] > 0 else 'red'
            alpha = 0.1
            ax1.axvspan(entry_time, exit_time, alpha=alpha, color=color)

        ax1.set_title('价格走势 + 交易信号', fontsize=12, fontweight='bold')
        ax1.set_ylabel('价格')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # 子图2: Timing Score
        ax2 = axes[1]
        ax2.plot(df.index, timing_score, label='Timing Score', color='purple', linewidth=1.5)
        ax2.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax2.axhline(y=buy_threshold, color='green', linestyle=':', alpha=0.7, label=f'买入阈值 ({buy_threshold})')
        ax2.axhline(y=sell_threshold, color='red', linestyle=':', alpha=0.7, label=f'卖出阈值 ({sell_threshold})')

        # 填充买卖区域
        ax2.fill_between(df.index, timing_score, buy_threshold,
                        where=(timing_score > buy_threshold), color='green', alpha=0.2, label='买入区域')
        ax2.fill_between(df.index, timing_score, sell_threshold,
                        where=(timing_score < sell_threshold), color='red', alpha=0.2, label='卖出区域')

        ax2.set_title('Timing Score = Trend - Emotion', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Timing Score')
        ax2.legend(loc='upper left', fontsize=8)
        ax2.grid(True, alpha=0.3)

        # 子图3: Trend Score
        ax3 = axes[2]
        ax3.plot(df.index, trend_score, label='Trend Score', color='blue', linewidth=1.5)
        ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax3.fill_between(df.index, trend_score, 0,
                        where=(trend_score > 0), color='green', alpha=0.3, label='看涨')
        ax3.fill_between(df.index, trend_score, 0,
                        where=(trend_score < 0), color='red', alpha=0.3, label='看跌')

        ax3.set_title('趋势得分 (40个线性回归指标)', fontsize=12, fontweight='bold')
        ax3.set_ylabel('Trend Score')
        ax3.legend(loc='upper left')
        ax3.grid(True, alpha=0.3)

        # 子图4: Emotion Index
        ax4 = axes[3]
        ax4.plot(df.index, emotion_index, label='Emotion Index', color='orange', linewidth=1.5)
        ax4.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax4.axhline(y=0.5, color='red', linestyle=':', alpha=0.5, label='超买')
        ax4.axhline(y=-0.5, color='green', linestyle=':', alpha=0.5, label='超卖')
        ax4.fill_between(df.index, emotion_index, 0,
                        where=(emotion_index > 0), color='orange', alpha=0.3)
        ax4.fill_between(df.index, emotion_index, 0,
                        where=(emotion_index < 0), color='blue', alpha=0.3)

        ax4.set_title('情绪指数 (12个震荡指标)', fontsize=12, fontweight='bold')
        ax4.set_ylabel('Emotion Index')
        ax4.legend(loc='upper left')
        ax4.grid(True, alpha=0.3)

        # 子图5: 资金曲线（Equity Curve）
        ax5 = axes[4]
        if trades:
            # 计算累计收益
            pnl_percents = [t['pnl_percent'] for t in trades]
            cumulative_returns = np.cumsum([0] + pnl_percents)
            trade_times = [pd.to_datetime(trades[0]['entry_time'])] + \
                         [pd.to_datetime(t['exit_time']) for t in trades]

            ax5.plot(trade_times, cumulative_returns, label='累计收益率', color='navy',
                    linewidth=2, marker='o', markersize=4)
            ax5.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            ax5.fill_between(trade_times, cumulative_returns, 0,
                           where=(np.array(cumulative_returns) > 0), color='green', alpha=0.2)
            ax5.fill_between(trade_times, cumulative_returns, 0,
                           where=(np.array(cumulative_returns) < 0), color='red', alpha=0.2)

            # 显示关键统计
            metrics = result['metrics']
            stats_text = f"交易数: {metrics['total_trades']}\n" \
                        f"胜率: {metrics['win_rate']:.1f}%\n" \
                        f"累计收益: {metrics['total_pnl_percent']:.2f}%\n" \
                        f"夏普比率: {metrics['sharpe_ratio']:.2f}\n" \
                        f"最大回撤: {metrics['max_drawdown']:.2f}%"

            ax5.text(0.02, 0.98, stats_text, transform=ax5.transAxes,
                    fontsize=10, verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        ax5.set_title('资金曲线 (Equity Curve)', fontsize=12, fontweight='bold')
        ax5.set_ylabel('累计收益率 (%)')
        ax5.set_xlabel('时间')
        ax5.legend(loc='upper left')
        ax5.grid(True, alpha=0.3)

        # 格式化x轴日期
        for ax in axes:
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')

        plt.tight_layout()

        # 保存图表
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()

        logger.info(f"✅ 回测图表已保存: {output_file}")
        return output_file

    except Exception as e:
        logger.error(f"生成图表失败: {e}", exc_info=True)
        return None
