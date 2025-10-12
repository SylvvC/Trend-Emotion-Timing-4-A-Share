"""
回测技术指标 - 从交易所API直接拉取历史数据并输出JSON日志
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
import logging
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from core.technical_indicators import TechnicalIndicators
from core.anchoring_mechanism import AnchoringMechanism
from core.config import DEFAULT_SYMBOLS
from core.data_processor import CryptoDataProcessor

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BacktestLogger:
    """JSON格式回测日志记录器"""

    def __init__(self, output_file: str = None):
        self.output_file = output_file or f"backtest_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        self.trades = []
        self.signals = []
        self.metrics = {}

    def log_signal(self, timestamp: datetime, signal_type: str, timing_score: float,
                   trend_score: float, emotion_index: float, price: float, **kwargs):
        """记录交易信号"""
        signal = {
            'timestamp': timestamp.isoformat(),
            'signal_type': signal_type,
            'timing_score': float(timing_score),
            'trend_score': float(trend_score),
            'emotion_index': float(emotion_index),
            'price': float(price),
            **kwargs
        }
        self.signals.append(signal)

    def log_trade(self, entry_time: datetime, exit_time: datetime,
                  direction: str, entry_price: float, exit_price: float,
                  pnl: float, pnl_percent: float, **kwargs):
        """记录交易"""
        trade = {
            'entry_time': entry_time.isoformat(),
            'exit_time': exit_time.isoformat(),
            'direction': direction,
            'entry_price': float(entry_price),
            'exit_price': float(exit_price),
            'pnl': float(pnl),
            'pnl_percent': float(pnl_percent),
            **kwargs
        }
        self.trades.append(trade)

    def log_metrics(self, **metrics):
        """记录回测指标"""
        self.metrics.update(metrics)

    def save(self):
        """保存到JSON文件"""
        output = {
            'backtest_info': {
                'timestamp': datetime.now().isoformat(),
                'total_signals': len(self.signals),
                'total_trades': len(self.trades)
            },
            'metrics': self.metrics,
            'trades': self.trades,
            'signals': self.signals
        }

        with open(self.output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        logger.info(f"回测日志已保存至: {self.output_file}")
        return self.output_file


class APIDataFetcher:
    """从交易所API直接拉取K线数据"""

    def __init__(self, days: int = 30):
        """
        Args:
            days: 拉取的历史数据天数（默认30天）
        """
        self.days = days
        self.processor = None

    async def __aenter__(self):
        self.processor = CryptoDataProcessor()
        await self.processor.initialize()
        logger.info(f"数据处理器初始化完成，将拉取 {self.days} 天的历史数据")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.processor:
            await self.processor.cleanup()

    async def fetch_symbol_data(self, symbol: str, timeframe: str = '15m') -> Optional[pd.DataFrame]:
        """
        从交易所API获取单个标的数据

        Args:
            symbol: 交易对符号，如 'BTC/USDT'
            timeframe: K线周期，如 '15m', '1h', '4h', '1d'

        Returns:
            包含OHLCV数据的DataFrame
        """
        try:
            logger.info(f"{symbol}: 开始拉取 {self.days} 天的 {timeframe} K线数据...")

            # 从API拉取历史数据
            df = await self.processor.fetch_historical_data(
                symbol=symbol,
                days=self.days,
                timeframe=timeframe
            )

            if df is None or df.empty:
                logger.warning(f"{symbol}: 未获取到数据")
                return None

            logger.info(f"{symbol}: 成功获取 {len(df)} 条数据 "
                       f"({df.index[0].strftime('%Y-%m-%d %H:%M')} 至 "
                       f"{df.index[-1].strftime('%Y-%m-%d %H:%M')})")

            return df

        except Exception as e:
            logger.error(f"{symbol}: 数据拉取失败: {e}")
            return None

    async def fetch_multiple_symbols(self, symbols: List[str], timeframe: str = '15m') -> Dict[str, pd.DataFrame]:
        """
        批量获取多个标的数据

        Args:
            symbols: 交易对列表
            timeframe: K线周期

        Returns:
            字典，键为symbol，值为对应的DataFrame
        """
        results = {}

        for i, symbol in enumerate(symbols, 1):
            logger.info(f"\n[{i}/{len(symbols)}] 处理 {symbol}")

            df = await self.fetch_symbol_data(symbol, timeframe)
            if df is not None and not df.empty:
                results[symbol] = df

            # 添加延迟避免API限流
            if i < len(symbols):
                await asyncio.sleep(0.5)

        return results


class IndicatorBacktest:
    """技术指标回测引擎

    依据《Trend–Emotion–Timing》：
    - 仅在低情绪或情绪符号变化时评估趋势（锚定）
    - Timing = AnchoredTrend - Emotion
    - 多头进场：AnchoredTrend > trend_threshold 且 Timing 上穿 buy_threshold，且
      低情绪(|Emotion| < emotion_neutral_threshold)或刚发生情绪符号变化
    - 空头进场：AnchoredTrend < -trend_threshold 且 Timing 下破 sell_threshold，且
      低情绪(|Emotion| < emotion_neutral_threshold)或刚发生情绪符号变化
    - 多头出场：Timing 下穿 exit_long_threshold，或 AnchoredTrend 下破0，
      或 Emotion > extreme_emotion_threshold 且 Timing 走弱
    - 空头出场：Timing 上穿 exit_short_threshold，或 AnchoredTrend 上破0，
      或 Emotion < -extreme_emotion_threshold 且 Timing 走强
    """

    def __init__(
        self,
        buy_threshold: float = 1.0,
        sell_threshold: float = -1.0,
        *,
        trend_threshold: float = 0.5,
        emotion_neutral_threshold: float = 0.2,
        extreme_emotion_threshold: float = 0.5,
        exit_long_threshold: float = 0.0,
        exit_short_threshold: float = 0.0,
        cooldown_bars: int = 4,
        use_strict_counter_exit: bool = False,
        counter_exit_threshold: float = 1.0,
        taker_fee_rate: float = 0.001,
        slippage_bps: int = 5,
        min_hold_bars: int = 4,
    ):
        self.ti = TechnicalIndicators(enable_enhanced_indicators=False)
        self.am = AnchoringMechanism()
        # 进出场主阈值（论文建议 Timing 强信号 ~ ±1.0）
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        # 锚定趋势与情绪阈值
        self.trend_threshold = trend_threshold
        self.emotion_neutral_threshold = emotion_neutral_threshold
        self.extreme_emotion_threshold = extreme_emotion_threshold
        # 出场阈值与冷却期
        self.exit_long_threshold = exit_long_threshold
        self.exit_short_threshold = exit_short_threshold
        self.cooldown_bars = cooldown_bars
        # 退出与成本建模
        self.use_strict_counter_exit = use_strict_counter_exit
        self.counter_exit_threshold = counter_exit_threshold
        self.taker_fee_rate = taker_fee_rate
        self.slippage_bps = slippage_bps
        self.min_hold_bars = min_hold_bars

    def run_backtest(self, df: pd.DataFrame, symbol: str, logger: BacktestLogger) -> Dict:
        """
        执行回测

        Args:
            df: OHLCV数据
            symbol: 标的名称
            logger: 回测日志记录器

        Returns:
            回测结果字典
        """
        if df.empty or len(df) < 100:
            return {'error': '数据不足'}

        # 计算指标（与原始实时逻辑一致）
        trend_score = self.ti.calculate_trend_score(df['close'].values)
        emotion_index = self.ti.calculate_emotion_index(
            df['high'].values,
            df['low'].values,
            df['close'].values
        )
        anchored_trend_score = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
        timing_score = self.am.calculate_timing_indicator(anchored_trend_score, emotion_index)

        # 生成信号（传入锚定趋势用于条件过滤）
        signals = self._generate_signals(
            df, timing_score, trend_score, emotion_index, anchored_trend_score
        )

        # 执行交易模拟
        trades = self._simulate_trades(df, signals, logger)

        # 计算回测指标
        metrics = self._calculate_metrics(df, trades, timing_score)

        return {
            'symbol': symbol,
            'data_points': len(df),
            'signals': signals,
            'trades': trades,
            'metrics': metrics,
            # 添加用于可视化的数据
            'df': df,
            'timing_score': timing_score,
            'trend_score': trend_score,
            'emotion_index': emotion_index,
            'anchored_trend_score': anchored_trend_score
        }

    def _generate_signals(
        self,
        df: pd.DataFrame,
        timing_score: np.ndarray,
        trend_score: np.ndarray,
        emotion_index: np.ndarray,
        anchored_trend_score: np.ndarray,
    ) -> List[Dict]:
        """生成交易信号（锚定与低情绪 gating，含出场信号）"""
        signals: List[Dict] = []
        emotion_sign_changes = self.am.detect_emotion_sign_changes(emotion_index)

        # 冷却计数器，避免过度交易
        last_long_entry_idx: Optional[int] = None
        last_short_entry_idx: Optional[int] = None

        for i in range(1, len(timing_score)):
            if (
                np.isnan(timing_score[i])
                or np.isnan(timing_score[i - 1])
                or np.isnan(trend_score[i])
                or np.isnan(emotion_index[i])
                or np.isnan(anchored_trend_score[i])
            ):
                continue

            timestamp = df.index[i]
            price = float(df['close'].iloc[i])

            # 低情绪/符号变化 gating
            low_emotion = abs(emotion_index[i]) < self.emotion_neutral_threshold
            just_anchored = bool(emotion_sign_changes[i])

            # 进场条件
            crossed_buy_up = timing_score[i] > self.buy_threshold and timing_score[i - 1] <= self.buy_threshold
            crossed_sell_down = timing_score[i] < self.sell_threshold and timing_score[i - 1] >= self.sell_threshold

            # 多头进场
            if (
                crossed_buy_up
                and anchored_trend_score[i] > self.trend_threshold
                and (low_emotion or just_anchored)
                and (last_long_entry_idx is None or i - last_long_entry_idx >= self.cooldown_bars)
            ):
                signals.append(
                    {
                        'index': i,
                        'timestamp': timestamp,
                        'type': 'BUY',
                        'timing_score': float(timing_score[i]),
                        'trend_score': float(trend_score[i]),
                        'emotion_index': float(emotion_index[i]),
                        'anchored_trend_score': float(anchored_trend_score[i]),
                        'price': price,
                        'reason': 'Timing upcross & anchored_trend>thr & low_emotion/anchored',
                    }
                )
                last_long_entry_idx = i
                continue

            # 空头进场
            if (
                crossed_sell_down
                and anchored_trend_score[i] < -self.trend_threshold
                and (low_emotion or just_anchored)
                and (last_short_entry_idx is None or i - last_short_entry_idx >= self.cooldown_bars)
            ):
                signals.append(
                    {
                        'index': i,
                        'timestamp': timestamp,
                        'type': 'SELL',
                        'timing_score': float(timing_score[i]),
                        'trend_score': float(trend_score[i]),
                        'emotion_index': float(emotion_index[i]),
                        'anchored_trend_score': float(anchored_trend_score[i]),
                        'price': price,
                        'reason': 'Timing downcross & anchored_trend<-thr & low_emotion/anchored',
                    }
                )
                last_short_entry_idx = i
                continue

            # 出场条件（不反手时也能平仓）
            timing_falling = timing_score[i] < timing_score[i - 1]
            timing_rising = timing_score[i] > timing_score[i - 1]

            # 多头出场：严格 counter-signal 或组合条件
            if self.use_strict_counter_exit:
                exit_long = (
                    (timing_score[i] < -self.counter_exit_threshold and timing_score[i - 1] >= -self.counter_exit_threshold)
                )
            else:
                exit_long = (
                    (timing_score[i] < self.exit_long_threshold and timing_score[i - 1] >= self.exit_long_threshold)
                    or (anchored_trend_score[i - 1] > 0 and anchored_trend_score[i] <= 0)
                    or (emotion_index[i] > self.extreme_emotion_threshold and timing_falling)
                )
            if exit_long:
                signals.append(
                    {
                        'index': i,
                        'timestamp': timestamp,
                        'type': 'EXIT_LONG',
                        'timing_score': float(timing_score[i]),
                        'trend_score': float(trend_score[i]),
                        'emotion_index': float(emotion_index[i]),
                        'anchored_trend_score': float(anchored_trend_score[i]),
                        'price': price,
                        'reason': 'Exit long: timing down/anchored<=0/emotion overbought & weakening',
                    }
                )

            # 空头出场：严格 counter-signal 或组合条件
            if self.use_strict_counter_exit:
                exit_short = (
                    (timing_score[i] > self.counter_exit_threshold and timing_score[i - 1] <= self.counter_exit_threshold)
                )
            else:
                exit_short = (
                    (timing_score[i] > self.exit_short_threshold and timing_score[i - 1] <= self.exit_short_threshold)
                    or (anchored_trend_score[i - 1] < 0 and anchored_trend_score[i] >= 0)
                    or (emotion_index[i] < -self.extreme_emotion_threshold and timing_rising)
                )
            if exit_short:
                signals.append(
                    {
                        'index': i,
                        'timestamp': timestamp,
                        'type': 'EXIT_SHORT',
                        'timing_score': float(timing_score[i]),
                        'trend_score': float(trend_score[i]),
                        'emotion_index': float(emotion_index[i]),
                        'anchored_trend_score': float(anchored_trend_score[i]),
                        'price': price,
                        'reason': 'Exit short: timing up/anchored>=0/emotion oversold & strengthening',
                    }
                )

        return signals

    def _simulate_trades(self, df: pd.DataFrame, signals: List[Dict],
                        backtest_logger: BacktestLogger) -> List[Dict]:
        """模拟交易执行"""
        trades = []
        position = None  # 当前持仓 {'type': 'LONG/SHORT', 'entry_price': float, 'entry_time': datetime, 'entry_index': int}

        for signal in signals:
            # 记录信号到日志
            backtest_logger.log_signal(
                timestamp=signal['timestamp'],
                signal_type=signal['type'],
                timing_score=signal['timing_score'],
                trend_score=signal['trend_score'],
                emotion_index=signal['emotion_index'],
                price=signal['price'],
                reason=signal.get('reason', '')
            )

            if signal['type'] == 'BUY':
                # 如果有空头持仓，先平仓
                if position and position['type'] == 'SHORT':
                    pnl = position['entry_price'] - signal['price']
                    pnl_percent = (pnl / position['entry_price']) * 100
                    # 成本与滑点（双边）
                    roundtrip_cost_pct = (2 * (self.taker_fee_rate + (self.slippage_bps / 10000.0))) * 100
                    pnl_percent -= roundtrip_cost_pct

                    trade = {
                        'direction': 'SHORT',
                        'entry_time': position['entry_time'],
                        'entry_price': position['entry_price'],
                        'exit_time': signal['timestamp'],
                        'exit_price': signal['price'],
                        'pnl': pnl,
                        'pnl_percent': pnl_percent,
                        'holding_bars': signal['index'] - position['entry_index']
                    }
                    trades.append(trade)
                    backtest_logger.log_trade(**trade)
                    position = None

                # 开多头仓位
                if position is None:
                    position = {
                        'type': 'LONG',
                        'entry_price': signal['price'],
                        'entry_time': signal['timestamp'],
                        'entry_index': signal['index']
                    }

            elif signal['type'] == 'SELL':
                # 如果有多头持仓，先平仓
                if position and position['type'] == 'LONG':
                    pnl = signal['price'] - position['entry_price']
                    pnl_percent = (pnl / position['entry_price']) * 100
                    roundtrip_cost_pct = (2 * (self.taker_fee_rate + (self.slippage_bps / 10000.0))) * 100
                    pnl_percent -= roundtrip_cost_pct

                    trade = {
                        'direction': 'LONG',
                        'entry_time': position['entry_time'],
                        'entry_price': position['entry_price'],
                        'exit_time': signal['timestamp'],
                        'exit_price': signal['price'],
                        'pnl': pnl,
                        'pnl_percent': pnl_percent,
                        'holding_bars': signal['index'] - position['entry_index']
                    }
                    trades.append(trade)
                    backtest_logger.log_trade(**trade)
                    position = None

                # 开空头仓位
                if position is None:
                    position = {
                        'type': 'SHORT',
                        'entry_price': signal['price'],
                        'entry_time': signal['timestamp'],
                        'entry_index': signal['index']
                    }

            elif signal['type'] == 'EXIT_LONG':
                # 多头出场信号
                if position and position['type'] == 'LONG':
                    # 最小持仓期约束
                    if signal['index'] - position['entry_index'] < self.min_hold_bars:
                        continue
                    pnl = signal['price'] - position['entry_price']
                    pnl_percent = (pnl / position['entry_price']) * 100
                    roundtrip_cost_pct = (2 * (self.taker_fee_rate + (self.slippage_bps / 10000.0))) * 100
                    pnl_percent -= roundtrip_cost_pct

                    trade = {
                        'direction': 'LONG',
                        'entry_time': position['entry_time'],
                        'entry_price': position['entry_price'],
                        'exit_time': signal['timestamp'],
                        'exit_price': signal['price'],
                        'pnl': pnl,
                        'pnl_percent': pnl_percent,
                        'holding_bars': signal['index'] - position['entry_index']
                    }
                    trades.append(trade)
                    backtest_logger.log_trade(**trade)
                    position = None

            elif signal['type'] == 'EXIT_SHORT':
                # 空头出场信号
                if position and position['type'] == 'SHORT':
                    if signal['index'] - position['entry_index'] < self.min_hold_bars:
                        continue
                    pnl = position['entry_price'] - signal['price']
                    pnl_percent = (pnl / position['entry_price']) * 100
                    roundtrip_cost_pct = (2 * (self.taker_fee_rate + (self.slippage_bps / 10000.0))) * 100
                    pnl_percent -= roundtrip_cost_pct

                    trade = {
                        'direction': 'SHORT',
                        'entry_time': position['entry_time'],
                        'entry_price': position['entry_price'],
                        'exit_time': signal['timestamp'],
                        'exit_price': signal['price'],
                        'pnl': pnl,
                        'pnl_percent': pnl_percent,
                        'holding_bars': signal['index'] - position['entry_index']
                    }
                    trades.append(trade)
                    backtest_logger.log_trade(**trade)
                    position = None

        return trades

    def _calculate_metrics(self, df: pd.DataFrame, trades: List[Dict],
                          timing_score: np.ndarray) -> Dict:
        """计算回测指标"""
        if not trades:
            return {
                'total_trades': 0,
                'win_rate': 0.0,
                'total_pnl_percent': 0.0,
                'avg_pnl_percent': 0.0,
                'max_win': 0.0,
                'max_loss': 0.0,
                'sharpe_ratio': 0.0,
                'max_drawdown': 0.0
            }

        # 基础统计
        total_trades = len(trades)
        winning_trades = [t for t in trades if t['pnl'] > 0]
        losing_trades = [t for t in trades if t['pnl'] <= 0]

        win_rate = len(winning_trades) / total_trades * 100 if total_trades > 0 else 0

        # 盈亏统计
        pnl_percents = [t['pnl_percent'] for t in trades]
        total_pnl_percent = sum(pnl_percents)
        avg_pnl_percent = np.mean(pnl_percents)
        max_win = max(pnl_percents) if pnl_percents else 0
        max_loss = min(pnl_percents) if pnl_percents else 0

        # Sharpe Ratio (简化版本，假设无风险利率为0)
        returns_std = np.std(pnl_percents) if len(pnl_percents) > 1 else 0
        sharpe_ratio = (avg_pnl_percent / returns_std) if returns_std > 0 else 0

        # 最大回撤
        cumulative_returns = np.cumsum([0] + pnl_percents)
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdown = running_max - cumulative_returns
        max_drawdown = np.max(drawdown) if len(drawdown) > 0 else 0

        # 持仓时间统计
        holding_periods = [t['holding_bars'] for t in trades]
        avg_holding_bars = np.mean(holding_periods) if holding_periods else 0

        return {
            'total_trades': total_trades,
            'winning_trades': len(winning_trades),
            'losing_trades': len(losing_trades),
            'win_rate': float(win_rate),
            'total_pnl_percent': float(total_pnl_percent),
            'avg_pnl_percent': float(avg_pnl_percent),
            'max_win': float(max_win),
            'max_loss': float(max_loss),
            'sharpe_ratio': float(sharpe_ratio),
            'max_drawdown': float(max_drawdown),
            'avg_holding_bars': float(avg_holding_bars),
            'avg_holding_hours': float(avg_holding_bars * 0.25),  # 15分钟 = 0.25小时
            'timing_score_stats': {
                'mean': float(np.nanmean(timing_score)),
                'std': float(np.nanstd(timing_score)),
                'min': float(np.nanmin(timing_score)),
                'max': float(np.nanmax(timing_score))
            }
        }


async def backtest_single_symbol(
    symbol: str,
    timeframe: str = '15m',
    buy_threshold: float = 1.0,
    sell_threshold: float = -1.0,
    days: int = 30,
    *,
    trend_threshold: float = 0.5,
    emotion_neutral_threshold: float = 0.2,
    extreme_emotion_threshold: float = 0.5,
    exit_long_threshold: float = 0.0,
    exit_short_threshold: float = 0.0,
    cooldown_bars: int = 4,
    use_strict_counter_exit: bool = False,
    counter_exit_threshold: float = 1.0,
    taker_fee_rate: float = 0.001,
    slippage_bps: int = 5,
    min_hold_bars: int = 4,
) -> Dict:
    """
    回测单个标的

    Args:
        symbol: 交易对符号
        timeframe: K线周期
        buy_threshold: 买入阈值
        sell_threshold: 卖出阈值
        days: 拉取的历史数据天数

    Returns:
        回测结果字典
    """
    logger.info(f"\n{'='*60}")
    logger.info(f"开始回测: {symbol}")
    logger.info(f"参数: {timeframe} K线, {days}天数据, 买入阈值={buy_threshold}, 卖出阈值={sell_threshold}")
    logger.info(f"{'='*60}")

    # 确保输出目录存在
    results_dir = os.path.join(os.path.dirname(__file__), 'results')
    plots_dir = os.path.join(os.path.dirname(__file__), 'plots')
    os.makedirs(results_dir, exist_ok=True)
    os.makedirs(plots_dir, exist_ok=True)

    # 创建日志记录器
    log_file = os.path.join(results_dir, f"backtest_{symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    backtest_logger = BacktestLogger(log_file)

    async with APIDataFetcher(days=days) as fetcher:
        # 从API拉取数据
        df = await fetcher.fetch_symbol_data(symbol, timeframe)

        if df is None or df.empty:
            logger.error(f"{symbol}: 无法获取数据")
            return None

        # 执行回测
        backtest = IndicatorBacktest(
            buy_threshold,
            sell_threshold,
            trend_threshold=trend_threshold,
            emotion_neutral_threshold=emotion_neutral_threshold,
            extreme_emotion_threshold=extreme_emotion_threshold,
            exit_long_threshold=exit_long_threshold,
            exit_short_threshold=exit_short_threshold,
            cooldown_bars=cooldown_bars,
            use_strict_counter_exit=use_strict_counter_exit,
            counter_exit_threshold=counter_exit_threshold,
            taker_fee_rate=taker_fee_rate,
            slippage_bps=slippage_bps,
            min_hold_bars=min_hold_bars,
        )
        result = backtest.run_backtest(df, symbol, backtest_logger)

        if 'error' in result:
            logger.error(f"{symbol}: {result['error']}")
            return None

        # 输出结果
        metrics = result['metrics']
        logger.info(f"\n回测结果:")
        logger.info(f"  数据量: {result['data_points']} 条")
        logger.info(f"  数据时长: {days} 天")
        logger.info(f"  信号数: {len(result['signals'])} 个")
        logger.info(f"  交易数: {metrics['total_trades']} 笔")
        logger.info(f"  胜率: {metrics['win_rate']:.2f}%")
        logger.info(f"  累计收益: {metrics['total_pnl_percent']:.2f}%")
        logger.info(f"  平均收益: {metrics['avg_pnl_percent']:.2f}%")
        logger.info(f"  最大盈利: {metrics['max_win']:.2f}%")
        logger.info(f"  最大亏损: {metrics['max_loss']:.2f}%")
        logger.info(f"  夏普比率: {metrics['sharpe_ratio']:.2f}")
        logger.info(f"  最大回撤: {metrics['max_drawdown']:.2f}%")
        logger.info(f"  平均持仓: {metrics['avg_holding_hours']:.1f}小时")

        # 记录元数据并保存
        backtest_logger.log_metrics(
            symbol=symbol,
            timeframe=timeframe,
            days=days,
            buy_threshold=buy_threshold,
            sell_threshold=sell_threshold,
            data_start=df.index[0].isoformat(),
            data_end=df.index[-1].isoformat(),
            **metrics
        )

        saved_file = backtest_logger.save()
        logger.info(f"\nBacktest results saved to: {saved_file}")

        # Generate backtest chart
        try:
            # Save chart to plots directory
            chart_filename = f"backtest_{symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            chart_prefix = os.path.join(plots_dir, chart_filename)
            chart_file = generate_backtest_charts(
                result=result,
                symbol=symbol,
                buy_threshold=buy_threshold,
                sell_threshold=sell_threshold,
                output_prefix=chart_prefix
            )
            if chart_file:
                logger.info(f"Backtest chart saved to: {chart_file}")
        except Exception as e:
            logger.warning(f"Chart generation failed: {e}")

        return result


async def backtest_multiple_symbols(
    symbols: List[str] = None,
    timeframe: str = '15m',
    buy_threshold: float = 1.0,
    sell_threshold: float = -1.0,
    days: int = 30,
    *,
    trend_threshold: float = 0.5,
    emotion_neutral_threshold: float = 0.2,
    extreme_emotion_threshold: float = 0.5,
    exit_long_threshold: float = 0.0,
    exit_short_threshold: float = 0.0,
    cooldown_bars: int = 4,
    use_strict_counter_exit: bool = False,
    counter_exit_threshold: float = 1.0,
    taker_fee_rate: float = 0.001,
    slippage_bps: int = 5,
    min_hold_bars: int = 4,
) -> Dict:
    """
    批量回测多个标的

    Args:
        symbols: 交易对列表
        timeframe: K线周期
        buy_threshold: 买入阈值
        sell_threshold: 卖出阈值
        days: 拉取的历史数据天数

    Returns:
        回测结果列表
    """
    if symbols is None:
        symbols = DEFAULT_SYMBOLS[:10]  # 默认测试前10个

    logger.info(f"\n{'='*60}")
    logger.info(f"批量回测: {len(symbols)} 个标的")
    logger.info(f"参数: {timeframe} K线, {days}天数据")
    logger.info(f"{'='*60}")

    # 确保输出目录存在
    results_dir = os.path.join(os.path.dirname(__file__), 'results')
    os.makedirs(results_dir, exist_ok=True)

    results = []
    summary_file = os.path.join(results_dir, f"backtest_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    summary_logger = BacktestLogger(summary_file)

    async with APIDataFetcher(days=days) as fetcher:
        # 批量获取数据
        all_data = await fetcher.fetch_multiple_symbols(symbols, timeframe)

        logger.info(f"\n成功获取 {len(all_data)}/{len(symbols)} 个标的的数据")

        # 逐个回测
        backtest = IndicatorBacktest(
            buy_threshold,
            sell_threshold,
            trend_threshold=trend_threshold,
            emotion_neutral_threshold=emotion_neutral_threshold,
            extreme_emotion_threshold=extreme_emotion_threshold,
            exit_long_threshold=exit_long_threshold,
            exit_short_threshold=exit_short_threshold,
            cooldown_bars=cooldown_bars,
            use_strict_counter_exit=use_strict_counter_exit,
            counter_exit_threshold=counter_exit_threshold,
            taker_fee_rate=taker_fee_rate,
            slippage_bps=slippage_bps,
            min_hold_bars=min_hold_bars,
        )

        for symbol, df in all_data.items():
            logger.info(f"\n处理: {symbol}")

            result = backtest.run_backtest(df, symbol, summary_logger)

            if 'error' not in result:
                results.append(result)

                # 简要输出
                m = result['metrics']
                logger.info(f"  交易: {m['total_trades']}笔, "
                          f"胜率: {m['win_rate']:.1f}%, "
                          f"累计: {m['total_pnl_percent']:.2f}%, "
                          f"夏普: {m['sharpe_ratio']:.2f}")

    # 汇总统计
    if results:
        total_trades = sum(r['metrics']['total_trades'] for r in results)
        avg_win_rate = np.mean([r['metrics']['win_rate'] for r in results])
        total_pnl = sum(r['metrics']['total_pnl_percent'] for r in results)
        avg_sharpe = np.mean([r['metrics']['sharpe_ratio'] for r in results if not np.isnan(r['metrics']['sharpe_ratio'])])

        summary_metrics = {
            'total_symbols': len(results),
            'total_trades': total_trades,
            'avg_win_rate': float(avg_win_rate),
            'total_pnl_percent': float(total_pnl),
            'avg_sharpe_ratio': float(avg_sharpe),
            'best_symbol': max(results, key=lambda x: x['metrics']['total_pnl_percent'])['symbol'],
            'worst_symbol': min(results, key=lambda x: x['metrics']['total_pnl_percent'])['symbol']
        }

        logger.info(f"\n{'='*60}")
        logger.info(f"汇总统计:")
        logger.info(f"  测试标的: {summary_metrics['total_symbols']} 个")
        logger.info(f"  总交易数: {summary_metrics['total_trades']} 笔")
        logger.info(f"  平均胜率: {summary_metrics['avg_win_rate']:.2f}%")
        logger.info(f"  累计收益: {summary_metrics['total_pnl_percent']:.2f}%")
        logger.info(f"  平均夏普: {summary_metrics['avg_sharpe_ratio']:.2f}")
        logger.info(f"  最佳标的: {summary_metrics['best_symbol']}")
        logger.info(f"  最差标的: {summary_metrics['worst_symbol']}")
        logger.info(f"{'='*60}")

        # 保存汇总结果
        summary_logger.log_metrics(**summary_metrics)
        summary_logger.metrics['symbols_results'] = [
            {
                'symbol': r['symbol'],
                'trades': r['metrics']['total_trades'],
                'win_rate': r['metrics']['win_rate'],
                'pnl': r['metrics']['total_pnl_percent'],
                'sharpe': r['metrics']['sharpe_ratio']
            }
            for r in results
        ]
        summary_file = summary_logger.save()
        logger.info(f"\n汇总报告已保存至: {summary_file}")

    return results


def generate_backtest_charts(result: Dict, symbol: str, buy_threshold: float = 1.0,
                             sell_threshold: float = -1.0, output_prefix: str = None) -> str:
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
        anchored_trend = result.get('anchored_trend_score')
        signals = result['signals']
        trades = result['trades']

        # Create chart with 5 subplots
        fig, axes = plt.subplots(5, 1, figsize=(16, 14))
        fig.suptitle(f'{symbol} - Backtest Analysis Report', fontsize=16, fontweight='bold')

        # Subplot 1: Price + Trading Signals
        ax1 = axes[0]
        ax1.plot(df.index, df['close'], label='Price', linewidth=1.5, color='black', alpha=0.8)

        # Mark buy signals
        buy_signals = [s for s in signals if s['type'] == 'BUY']
        if buy_signals:
            buy_times = [s['timestamp'] for s in buy_signals]
            buy_prices = [s['price'] for s in buy_signals]
            ax1.scatter(buy_times, buy_prices, marker='^', color='green', s=150,
                       label=f'Buy Signals ({len(buy_signals)})', zorder=5, edgecolors='darkgreen', linewidths=2)

        # Mark sell signals
        sell_signals = [s for s in signals if s['type'] == 'SELL']
        if sell_signals:
            sell_times = [s['timestamp'] for s in sell_signals]
            sell_prices = [s['price'] for s in sell_signals]
            ax1.scatter(sell_times, sell_prices, marker='v', color='red', s=150,
                       label=f'Sell Signals ({len(sell_signals)})', zorder=5, edgecolors='darkred', linewidths=2)

        # Remove exit markers to declutter price chart

        # Mark trading zones
        for trade in trades:
            entry_time = pd.to_datetime(trade['entry_time'])
            exit_time = pd.to_datetime(trade['exit_time'])
            color = 'green' if trade['pnl'] > 0 else 'red'
            alpha = 0.1
            ax1.axvspan(entry_time, exit_time, alpha=alpha, color=color)

        ax1.set_title('Price Action + Trading Signals', fontsize=12, fontweight='bold')
        ax1.set_ylabel('Price')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # Subplot 2: Timing Score
        ax2 = axes[1]
        ax2.plot(df.index, timing_score, label='Timing Score', color='purple', linewidth=1.5)
        ax2.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax2.axhline(y=buy_threshold, color='green', linestyle=':', alpha=0.7, label=f'Buy Threshold ({buy_threshold})')
        ax2.axhline(y=sell_threshold, color='red', linestyle=':', alpha=0.7, label=f'Sell Threshold ({sell_threshold})')

        # Fill buy/sell zones
        ax2.fill_between(df.index, timing_score, buy_threshold,
                        where=(timing_score > buy_threshold), color='green', alpha=0.2, label='Buy Zone')
        ax2.fill_between(df.index, timing_score, sell_threshold,
                        where=(timing_score < sell_threshold), color='red', alpha=0.2, label='Sell Zone')

        ax2.set_title('Timing Score = Trend - Emotion', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Timing Score')
        ax2.legend(loc='upper left', fontsize=8)
        ax2.grid(True, alpha=0.3)

        # Subplot 3: Trend Score
        ax3 = axes[2]
        ax3.plot(df.index, trend_score, label='Trend Score', color='blue', linewidth=1.5)
        ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax3.fill_between(df.index, trend_score, 0,
                        where=(trend_score > 0), color='green', alpha=0.3, label='Bullish')
        ax3.fill_between(df.index, trend_score, 0,
                        where=(trend_score < 0), color='red', alpha=0.3, label='Bearish')

        ax3.set_title('Trend Score (40 Linear Regression Indicators)', fontsize=12, fontweight='bold')
        ax3.set_ylabel('Trend Score')
        ax3.legend(loc='upper left')
        ax3.grid(True, alpha=0.3)

        # Subplot 4: Emotion Index
        ax4 = axes[3]
        ax4.plot(df.index, emotion_index, label='Emotion Index', color='orange', linewidth=1.5)
        ax4.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax4.axhline(y=0.5, color='red', linestyle=':', alpha=0.5, label='Overbought')
        ax4.axhline(y=-0.5, color='green', linestyle=':', alpha=0.5, label='Oversold')
        ax4.fill_between(df.index, emotion_index, 0,
                        where=(emotion_index > 0), color='orange', alpha=0.3)
        ax4.fill_between(df.index, emotion_index, 0,
                        where=(emotion_index < 0), color='blue', alpha=0.3)

        ax4.set_title('Emotion Index (12 Oscillator Indicators)', fontsize=12, fontweight='bold')
        ax4.set_ylabel('Emotion Index')
        ax4.legend(loc='upper left')
        ax4.grid(True, alpha=0.3)

        # Subplot 5: Equity Curve
        ax5 = axes[4]
        if trades:
            # Calculate cumulative returns
            pnl_percents = [t['pnl_percent'] for t in trades]
            cumulative_returns = np.cumsum([0] + pnl_percents)
            trade_times = [pd.to_datetime(trades[0]['entry_time'])] + \
                         [pd.to_datetime(t['exit_time']) for t in trades]

            ax5.plot(trade_times, cumulative_returns, label='Cumulative Returns', color='navy',
                    linewidth=2, marker='o', markersize=4)
            ax5.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            ax5.fill_between(trade_times, cumulative_returns, 0,
                           where=(np.array(cumulative_returns) > 0), color='green', alpha=0.2)
            ax5.fill_between(trade_times, cumulative_returns, 0,
                           where=(np.array(cumulative_returns) < 0), color='red', alpha=0.2)

            # Display key statistics
            metrics = result['metrics']
            stats_text = f"Trades: {metrics['total_trades']}\n" \
                        f"Win Rate: {metrics['win_rate']:.1f}%\n" \
                        f"Total Return: {metrics['total_pnl_percent']:.2f}%\n" \
                        f"Sharpe Ratio: {metrics['sharpe_ratio']:.2f}\n" \
                        f"Max Drawdown: {metrics['max_drawdown']:.2f}%"

            ax5.text(0.02, 0.98, stats_text, transform=ax5.transAxes,
                    fontsize=10, verticalalignment='top',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        ax5.set_title('Equity Curve', fontsize=12, fontweight='bold')
        ax5.set_ylabel('Cumulative Returns (%)')
        ax5.set_xlabel('Time')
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

        logger.info(f"✅ Backtest chart saved: {output_file}")
        return output_file

    except Exception as e:
        logger.error(f"Chart generation failed: {e}", exc_info=True)
        return None


async def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='技术指标回测 - 从交易所API直接拉取历史数据',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 回测BTC/USDT，拉取30天数据
  python backtest/test_indicators.py --symbol BTC/USDT --days 30

  # 回测BTC/USDT，拉取60天数据，使用更严格的阈值
  python backtest/test_indicators.py --symbol BTC/USDT --days 60 --buy-threshold 0.9

  # 批量回测多个标的
  python backtest/test_indicators.py --symbols "BTC/USDT,ETH/USDT,BNB/USDT" --days 30

  # 批量回测默认标的列表（前10个）
  python backtest/test_indicators.py --batch --days 30
        """
    )

    parser.add_argument('--symbol', type=str, help='单个标的回测（如 BTC/USDT）')
    parser.add_argument('--symbols', type=str, help='多个标的回测（逗号分隔，如 BTC/USDT,ETH/USDT）')
    parser.add_argument('--batch', action='store_true', help='批量回测默认标的列表')
    parser.add_argument('--days', type=int, default=30, help='拉取的历史数据天数（默认30天）')
    parser.add_argument('--timeframe', type=str, default='15m', help='K线周期（默认15m，可选: 15m, 30m, 1h, 4h, 1d）')
    parser.add_argument('--buy-threshold', type=float, default=1.0, help='买入阈值（默认1.0，Timing强信号）')
    parser.add_argument('--sell-threshold', type=float, default=-1.0, help='卖出阈值（默认-1.0，Timing强信号）')
    # 高级参数：锚定趋势与情绪过滤、退出、成本、冷却/持有
    parser.add_argument('--trend-threshold', type=float, default=0.5, help='锚定趋势阈值（默认0.5）')
    parser.add_argument('--emotion-neutral-threshold', type=float, default=0.2, help='低情绪阈值（默认0.2）')
    parser.add_argument('--extreme-emotion-threshold', type=float, default=0.5, help='极端情绪阈值（默认0.5）')
    parser.add_argument('--exit-long-threshold', type=float, default=0.0, help='多头退出Timing阈值（默认0.0）')
    parser.add_argument('--exit-short-threshold', type=float, default=0.0, help='空头退出Timing阈值（默认0.0）')
    parser.add_argument('--cooldown-bars', type=int, default=4, help='进场冷却K线数（默认4）')
    parser.add_argument('--min-hold-bars', type=int, default=4, help='最小持仓K线数（默认4）')
    parser.add_argument('--use-strict-counter-exit', action='store_true', help='启用严格反向退出（默认关闭）')
    parser.add_argument('--counter-exit-threshold', type=float, default=1.0, help='严格反向退出Timing阈值（默认1.0）')
    parser.add_argument('--taker-fee-rate', type=float, default=0.001, help='单边吃单费率（默认0.001=0.1%）')
    parser.add_argument('--slippage-bps', type=int, default=5, help='单边滑点bps（默认5=0.05%）')

    args = parser.parse_args()

    try:
        if args.symbol:
            # 单个标的回测
            await backtest_single_symbol(
                symbol=args.symbol,
                timeframe=args.timeframe,
                buy_threshold=args.buy_threshold,
                sell_threshold=args.sell_threshold,
                days=args.days,
                trend_threshold=args.trend_threshold,
                emotion_neutral_threshold=args.emotion_neutral_threshold,
                extreme_emotion_threshold=args.extreme_emotion_threshold,
                exit_long_threshold=args.exit_long_threshold,
                exit_short_threshold=args.exit_short_threshold,
                cooldown_bars=args.cooldown_bars,
                min_hold_bars=args.min_hold_bars,
                use_strict_counter_exit=args.use_strict_counter_exit,
                counter_exit_threshold=args.counter_exit_threshold,
                taker_fee_rate=args.taker_fee_rate,
                slippage_bps=args.slippage_bps,
            )

        elif args.symbols:
            # 指定多个标的回测
            symbols = [s.strip() for s in args.symbols.split(',')]
            await backtest_multiple_symbols(
                symbols=symbols,
                timeframe=args.timeframe,
                buy_threshold=args.buy_threshold,
                sell_threshold=args.sell_threshold,
                days=args.days,
                trend_threshold=args.trend_threshold,
                emotion_neutral_threshold=args.emotion_neutral_threshold,
                extreme_emotion_threshold=args.extreme_emotion_threshold,
                exit_long_threshold=args.exit_long_threshold,
                exit_short_threshold=args.exit_short_threshold,
                cooldown_bars=args.cooldown_bars,
                min_hold_bars=args.min_hold_bars,
                use_strict_counter_exit=args.use_strict_counter_exit,
                counter_exit_threshold=args.counter_exit_threshold,
                taker_fee_rate=args.taker_fee_rate,
                slippage_bps=args.slippage_bps,
            )

        elif args.batch:
            # 批量回测
            await backtest_multiple_symbols(
                symbols=None,  # 使用默认列表
                timeframe=args.timeframe,
                buy_threshold=args.buy_threshold,
                sell_threshold=args.sell_threshold,
                days=args.days,
                trend_threshold=args.trend_threshold,
                emotion_neutral_threshold=args.emotion_neutral_threshold,
                extreme_emotion_threshold=args.extreme_emotion_threshold,
                exit_long_threshold=args.exit_long_threshold,
                exit_short_threshold=args.exit_short_threshold,
                cooldown_bars=args.cooldown_bars,
                min_hold_bars=args.min_hold_bars,
                use_strict_counter_exit=args.use_strict_counter_exit,
                counter_exit_threshold=args.counter_exit_threshold,
                taker_fee_rate=args.taker_fee_rate,
                slippage_bps=args.slippage_bps,
            )

        else:
            # 默认：单个标的示例
            logger.info("未指定标的，使用 BTC/USDT 作为示例")
            await backtest_single_symbol(
                symbol='BTC/USDT',
                timeframe=args.timeframe,
                buy_threshold=args.buy_threshold,
                sell_threshold=args.sell_threshold,
                days=args.days
            )

    except Exception as e:
        logger.error(f"回测失败: {e}", exc_info=True)


if __name__ == "__main__":
    asyncio.run(main())
