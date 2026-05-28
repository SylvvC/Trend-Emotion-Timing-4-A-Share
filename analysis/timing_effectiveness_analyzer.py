"""
Timing 有效性分析脚本

用途：
- 模式1（log）：分析回测 JSON 日志中信号与交易的关系（入场时的 Timing 分布、胜负分组对比）。
- 模式2（symbol）：直接拉取数据计算 Timing 序列，对不同分箱与不同前瞻持有期（h）的条件期望与胜率进行评估。

建议放在 analysis/ 目录下运行，例如：
- python analysis/timing_effectiveness_analyzer.py --mode log --log backtest/results/backtest_300750_20250101_120000.json
- python analysis/timing_effectiveness_analyzer.py --mode symbol --symbol 300750 --timeframe daily --days 365
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd

# 项目内模块
import os
import sys

# Ensure project root is on sys.path when running as a standalone script
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from core.technical_indicators import TechnicalIndicators
from core.anchoring_mechanism import AnchoringMechanism
from core.data_processor import CryptoDataProcessor

logger = logging.getLogger(__name__)


@dataclass
class BinStat:
    bin_label: str
    count: int
    win_rate: float
    avg_return_pct: float
    std_return_pct: float


def load_backtest_log(path: str) -> Dict:
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data


def analyze_log_signals_vs_trades(data: Dict) -> Dict:
    """分析回测日志中信号与交易的关系（入场时的 Timing 与胜负）"""
    signals = data.get('signals', [])
    trades = data.get('trades', [])

    if not signals or not trades:
        return {"error": "日志中无信号或交易数据"}

    # 建立以 entry_time 对应的信号映射（BUY->LONG, SELL->SHORT）
    signal_map: Dict[str, Dict] = {}
    for s in signals:
        ts = s.get('timestamp')
        signal_map[ts] = s

    timing_win: List[float] = []
    timing_loss: List[float] = []

    for t in trades:
        entry_time = t.get('entry_time')
        direction = t.get('direction')
        pnl = float(t.get('pnl_percent', 0.0))
        s = signal_map.get(entry_time)
        if s is None:
            # 找不到对应信号，跳过
            continue
        timing_val = float(s.get('timing_score', np.nan))
        if np.isnan(timing_val):
            continue
        if pnl > 0:
            timing_win.append(timing_val)
        else:
            timing_loss.append(timing_val)

    def summary(vals: List[float]) -> Dict:
        if not vals:
            return {"count": 0, "mean": np.nan, "std": np.nan, "min": np.nan, "max": np.nan}
        arr = np.asarray(vals, dtype=np.float64)
        return {
            "count": int(arr.size),
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "min": float(np.min(arr)),
            "max": float(np.max(arr)),
        }

    result = {
        "timing_at_entry_win": summary(timing_win),
        "timing_at_entry_loss": summary(timing_loss),
    }
    return result


def fetch_df(symbol: str, timeframe: str, days: int) -> Optional[pd.DataFrame]:
    """通过数据处理器拉取历史 K 线数据"""
    async def _fetch() -> Optional[pd.DataFrame]:
        processor = CryptoDataProcessor()
        await processor.initialize()
        try:
            df = await processor.fetch_historical_data(symbol=symbol, days=days, timeframe=timeframe)
            return df
        finally:
            await processor.cleanup()

    # 使用异步事件循环
    import asyncio
    return asyncio.run(_fetch())


def compute_timing_bins_stats(
    df: pd.DataFrame,
    bins: List[float],
    horizons: List[int],
) -> Dict[str, List[BinStat]]:
    """计算 Timing 分箱在不同前瞻期的条件统计（均值/胜率/样本数）"""
    ti = TechnicalIndicators(enable_enhanced_indicators=False)
    am = AnchoringMechanism()

    prices = df['close'].values.astype(np.float64)
    trend = ti.calculate_trend_score(prices)
    emotion = ti.calculate_emotion_index(df['high'].values, df['low'].values, prices)
    anchored = am.calculate_anchored_trend_score(trend, emotion)
    timing = am.calculate_timing_indicator(anchored, emotion)

    timing_series = pd.Series(timing, index=df.index)
    results: Dict[str, List[BinStat]] = {}

    # 分箱标签
    labels = []
    for i in range(len(bins) - 1):
        labels.append(f"[{bins[i]:.2f}, {bins[i+1]:.2f})")

    for h in horizons:
        # 计算 h 根 K 线后的未来收益（百分比）
        future = pd.Series(np.nan, index=df.index, dtype=np.float64)
        shifted = df['close'].shift(-h)
        valid = (~df['close'].isna()) & (~shifted.isna())
        future.loc[valid] = (shifted[valid] - df['close'][valid]) / df['close'][valid] * 100.0

        # 统计每个分箱的条件期望与胜率
        stats: List[BinStat] = []
        for i in range(len(bins) - 1):
            lo, hi = bins[i], bins[i + 1]
            mask = (timing_series >= lo) & (timing_series < hi) & future.notna()
            sample = future[mask]
            if sample.empty:
                stats.append(BinStat(labels[i], 0, 0.0, np.nan, np.nan))
                continue
            wins = (sample > 0).sum()
            win_rate = wins / sample.size * 100.0
            avg_ret = float(sample.mean())
            std_ret = float(sample.std()) if sample.size > 1 else 0.0
            stats.append(BinStat(labels[i], int(sample.size), float(win_rate), avg_ret, std_ret))

        results[f"h={h}"] = stats

    # 附加：Timing 的整体分布特征
    timing_valid = timing_series.dropna()
    results["timing_distribution"] = [
        BinStat("overall", int(timing_valid.size), 0.0, float(timing_valid.mean()), float(timing_valid.std()))
    ]
    return results


def print_log_analysis(result: Dict) -> None:
    logger.info("日志信号-交易分析：")
    win = result.get("timing_at_entry_win", {})
    loss = result.get("timing_at_entry_loss", {})
    print(f"赢单 Timing: count={win.get('count')}, mean={win.get('mean'):.3f}, std={win.get('std'):.3f},"
          f" min={win.get('min'):.3f}, max={win.get('max'):.3f}")
    print(f"亏单 Timing: count={loss.get('count')}, mean={loss.get('mean'):.3f}, std={loss.get('std'):.3f},"
          f" min={loss.get('min'):.3f}, max={loss.get('max'):.3f}")


def print_bins_stats(results: Dict[str, List[BinStat]]) -> None:
    logger.info("Timing 分箱条件统计：")
    for key, stats in results.items():
        if key == "timing_distribution":
            dist = stats[0]
            print(f"Timing整体：count={dist.count}, mean={dist.avg_return_pct:.3f}, std={dist.std_return_pct:.3f}")
            continue
        print(f"前瞻期 {key}：")
        for s in stats:
            print(f"  bin={s.bin_label} | n={s.count} | win_rate={s.win_rate:.1f}% | avg={s.avg_return_pct:.3f}% | std={s.std_return_pct:.3f}%")


def parse_list_int(s: str) -> List[int]:
    return [int(x.strip()) for x in s.split(',') if x.strip()]


def parse_list_float(s: str) -> List[float]:
    return [float(x.strip()) for x in s.split(',') if x.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Timing 有效性分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例：\n"
            "  分析日志：python analysis/timing_effectiveness_analyzer.py --mode log --log backtest/results/xxx.json\n"
            "  分箱评估：python analysis/timing_effectiveness_analyzer.py --mode symbol --symbol 300750 --timeframe daily --days 365\n"
        ),
    )
    parser.add_argument('--mode', choices=['log', 'symbol'], required=True, help='分析模式: log 或 symbol')
    parser.add_argument('--log', type=str, help='回测日志 JSON 路径（mode=log 时必填）')
    parser.add_argument('--symbol', type=str, help='A股代码，如 300750 或 sh000300（mode=symbol 时必填）')
    parser.add_argument('--timeframe', type=str, default='daily', help='K线周期（默认daily）')
    parser.add_argument('--days', type=int, default=30, help='历史天数（默认30）')
    parser.add_argument('--horizons', type=str, default='4,8,16', help='前瞻持有期（K线数，逗号分隔）')
    parser.add_argument('--bins', type=str, default='-2,-1,-0.5,0.5,1,2', help='Timing 分箱边界（逗号分隔）')

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    if args.mode == 'log':
        if not args.log:
            raise SystemExit('请提供 --log 路径')
        data = load_backtest_log(args.log)
        result = analyze_log_signals_vs_trades(data)
        if 'error' in result:
            print(result['error'])
        else:
            print_log_analysis(result)
    else:
        if not args.symbol:
            raise SystemExit('请提供 --symbol')
        df = fetch_df(args.symbol, args.timeframe, args.days)
        if df is None or df.empty:
            raise SystemExit('无法获取数据或数据为空')
        horizons = parse_list_int(args.horizons)
        bins = parse_list_float(args.bins)
        results = compute_timing_bins_stats(df, bins, horizons)
        print_bins_stats(results)


if __name__ == '__main__':
    main()
