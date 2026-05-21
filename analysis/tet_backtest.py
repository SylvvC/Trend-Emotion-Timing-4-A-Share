#!/usr/bin/env python3
"""
TET Trading System Backtest Framework
基于Trend-Emotion-Timing信号的交易系统回测
"""

import asyncio
import sys
import os
import argparse
import logging
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TETTradingSystem:
    """TET交易系统"""
    
    def __init__(self, initial_capital: float = 10000.0, 
                 max_position_size: float = 0.3, 
                 stop_loss: float = 0.05,
                 take_profit: float = 0.15):
        """
        初始化交易系统
        
        Args:
            initial_capital: 初始资金
            max_position_size: 最大仓位比例 (0.3 = 30%)
            stop_loss: 止损比例 (0.05 = 5%)
            take_profit: 止盈比例 (0.15 = 15%)
        """
        self.initial_capital = initial_capital
        self.max_position_size = max_position_size
        self.stop_loss = stop_loss
        self.take_profit = take_profit
        
        # 交易规则参数
        self.strong_signal_threshold = 1.5    # 强信号阈值
        self.weak_signal_threshold = 1.0      # 弱信号阈值
        self.confidence_threshold = 0.75      # 最低信心度要求
        
        # 仓位管理
        self.position_sizes = {
            'STRONG_BUY': 0.8,   # 强买信号：80%最大仓位
            'BUY': 0.5,          # 买信号：50%最大仓位
            'STRONG_SELL': 0.0,  # 强卖信号：清仓
            'SELL': 0.2,         # 卖信号：减至20%最大仓位
            'HOLD': None         # 持有：不改变仓位
        }
        
    def calculate_position_size(self, signal_type: str, timing_value: float, 
                              current_capital: float, current_position: float) -> float:
        """
        计算目标仓位大小
        
        Args:
            signal_type: 信号类型
            timing_value: 时机指标值
            current_capital: 当前资金
            current_position: 当前仓位价值
            
        Returns:
            目标仓位价值
        """
        if signal_type not in self.position_sizes:
            return current_position
            
        target_ratio = self.position_sizes[signal_type]
        if target_ratio is None:  # HOLD信号
            return current_position
            
        # 根据信号强度调整仓位
        signal_strength = min(abs(timing_value) / 2.0, 1.0)
        if signal_strength < self.confidence_threshold:
            target_ratio *= signal_strength / self.confidence_threshold
            
        max_position_value = current_capital * self.max_position_size
        return max_position_value * target_ratio
    
    def should_enter_trade(self, signal_type: str, timing_value: float, 
                          confidence: float, current_position: float) -> bool:
        """判断是否应该入场"""
        
        # 必须是买入信号
        if signal_type not in ['BUY', 'STRONG_BUY']:
            return False
            
        # 信心度必须达标
        if confidence < self.confidence_threshold:
            return False
            
        # 时机指标必须足够强
        if abs(timing_value) < self.weak_signal_threshold:
            return False
            
        # 当前没有仓位或仓位很小
        return current_position < self.initial_capital * 0.1
    
    def should_exit_trade(self, signal_type: str, timing_value: float,
                         entry_price: float, current_price: float) -> Tuple[bool, str]:
        """判断是否应该出场"""
        
        # 计算收益率
        return_pct = (current_price - entry_price) / entry_price
        
        # 止损
        if return_pct <= -self.stop_loss:
            return True, "STOP_LOSS"
            
        # 止盈
        if return_pct >= self.take_profit:
            return True, "TAKE_PROFIT"
            
        # 信号转为卖出
        if signal_type in ['SELL', 'STRONG_SELL']:
            return True, "SIGNAL_EXIT"
            
        # 时机指标转负且较强
        if timing_value < -self.weak_signal_threshold:
            return True, "TIMING_EXIT"
            
        return False, ""

class TETBacktester:
    """TET回测器"""
    
    def __init__(self, trading_system: TETTradingSystem):
        self.trading_system = trading_system
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        
    async def run_backtest(self, symbol: str, days: int, timeframe: str = '1h') -> Dict:
        """
        运行回测
        
        Args:
            symbol: 交易标的
            days: 回测天数
            timeframe: 时间框架
            
        Returns:
            回测结果
        """
        logger.info(f"Starting backtest for {symbol} over {days} days with {timeframe} timeframe")
        
        # 获取历史数据
        async with CryptoDataProcessor() as processor:
            data = await processor.fetch_historical_data(symbol, days, timeframe)
            
            if data.empty:
                logger.error(f"No data received for {symbol}")
                return None
                
            logger.info(f"Received {len(data)} data points from {data.index[0]} to {data.index[-1]}")
            
            # 处理数据
            processed_data = processor.process_market_data(data)
            
            # 计算指标
            prices = processed_data['close']
            high = processed_data['high']
            low = processed_data['low']
            
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            
            # 生成交易信号
            signals = self._generate_trading_signals(
                timing_indicator, anchored_trend, emotion_index, processed_data['datetime']
            )
            
            # 执行回测
            backtest_results = self._simulate_trading(signals, prices, processed_data['datetime'])
            
            # 计算性能指标
            performance_metrics = self._calculate_performance_metrics(backtest_results, prices)
            
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'days': days,
                'data_points': len(data),
                'signals': signals,
                'trades': backtest_results['trades'],
                'portfolio_history': backtest_results['portfolio_history'],
                'performance': performance_metrics
            }
    
    def _generate_trading_signals(self, timing_indicator: np.ndarray, 
                                anchored_trend: np.ndarray, emotion_index: np.ndarray,
                                datetime_index: pd.Index) -> List[Dict]:
        """生成交易信号"""
        
        signals = []
        
        for i in range(len(timing_indicator)):
            if np.isnan(timing_indicator[i]):
                continue
                
            timing_val = timing_indicator[i]
            trend_val = anchored_trend[i] if not np.isnan(anchored_trend[i]) else 0
            emotion_val = emotion_index[i] if not np.isnan(emotion_index[i]) else 0
            
            # 确定信号类型
            if timing_val > 1.5:
                signal_type = 'STRONG_BUY'
            elif timing_val > 1.0:
                signal_type = 'BUY'
            elif timing_val < -1.5:
                signal_type = 'STRONG_SELL'
            elif timing_val < -1.0:
                signal_type = 'SELL'
            else:
                signal_type = 'HOLD'
                
            # 计算信心度
            confidence = min(abs(timing_val) / 2.0, 1.0)
            
            signals.append({
                'timestamp': datetime_index[i],
                'index': i,
                'signal_type': signal_type,
                'timing_value': timing_val,
                'trend_value': trend_val,
                'emotion_value': emotion_val,
                'confidence': confidence
            })
            
        return signals
    
    def _simulate_trading(self, signals: List[Dict], prices: np.ndarray, 
                         datetime_index: pd.Index) -> Dict:
        """模拟交易执行"""
        
        # 初始状态
        capital = self.trading_system.initial_capital
        position_shares = 0.0
        position_value = 0.0
        entry_price = 0.0
        
        trades = []
        portfolio_history = []
        
        for signal in signals:
            i = signal['index']
            current_price = prices[i]
            current_time = signal['timestamp']
            
            # 更新当前仓位价值
            position_value = position_shares * current_price
            total_value = capital + position_value
            
            # 记录组合历史
            portfolio_history.append({
                'timestamp': current_time,
                'price': current_price,
                'capital': capital,
                'position_value': position_value,
                'total_value': total_value,
                'signal_type': signal['signal_type'],
                'timing_value': signal['timing_value']
            })
            
            # 如果有持仓，检查是否需要出场
            if position_shares > 0:
                should_exit, exit_reason = self.trading_system.should_exit_trade(
                    signal['signal_type'], signal['timing_value'], 
                    entry_price, current_price
                )
                
                if should_exit:
                    # 平仓
                    sell_value = position_shares * current_price
                    capital += sell_value
                    
                    trade_return = (current_price - entry_price) / entry_price
                    
                    trades.append({
                        'entry_time': entry_time,
                        'exit_time': current_time,
                        'entry_price': entry_price,
                        'exit_price': current_price,
                        'shares': position_shares,
                        'return_pct': trade_return,
                        'profit_loss': sell_value - (position_shares * entry_price),
                        'exit_reason': exit_reason
                    })
                    
                    position_shares = 0.0
                    position_value = 0.0
                    entry_price = 0.0
                    
                    logger.info(f"Exit trade at {current_time}: {exit_reason}, Return: {trade_return:.2%}")
            
            # 检查是否需要入场
            if position_shares == 0 and self.trading_system.should_enter_trade(
                signal['signal_type'], signal['timing_value'], 
                signal['confidence'], position_value
            ):
                # 计算买入金额
                target_position_value = self.trading_system.calculate_position_size(
                    signal['signal_type'], signal['timing_value'], capital, 0
                )
                
                if target_position_value > 100:  # 最小交易金额
                    buy_amount = min(target_position_value, capital * 0.99)  # 留1%现金
                    position_shares = buy_amount / current_price
                    capital -= buy_amount
                    entry_price = current_price
                    entry_time = current_time
                    
                    logger.info(f"Enter trade at {current_time}: {signal['signal_type']}, "
                              f"Price: ${current_price:.2f}, Amount: ${buy_amount:.2f}")
        
        # 如果最后还有持仓，按最后价格平仓
        if position_shares > 0:
            final_price = prices[-1]
            final_value = position_shares * final_price
            capital += final_value
            
            trade_return = (final_price - entry_price) / entry_price
            
            trades.append({
                'entry_time': entry_time,
                'exit_time': datetime_index[-1],
                'entry_price': entry_price,
                'exit_price': final_price,
                'shares': position_shares,
                'return_pct': trade_return,
                'profit_loss': final_value - (position_shares * entry_price),
                'exit_reason': 'END_OF_BACKTEST'
            })
        
        return {
            'trades': trades,
            'portfolio_history': portfolio_history,
            'final_capital': capital
        }
    
    def _calculate_performance_metrics(self, backtest_results: Dict, prices: np.ndarray) -> Dict:
        """计算性能指标"""
        
        trades = backtest_results['trades']
        portfolio_history = backtest_results['portfolio_history']
        
        if not trades or not portfolio_history:
            return {'error': 'No trades or portfolio history'}
        
        # 基础统计
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t['return_pct'] > 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        # 收益统计
        trade_returns = [t['return_pct'] for t in trades]
        avg_return_per_trade = np.mean(trade_returns) if trade_returns else 0
        best_trade = max(trade_returns) if trade_returns else 0
        worst_trade = min(trade_returns) if trade_returns else 0
        
        # 组合统计
        initial_value = self.trading_system.initial_capital
        final_value = backtest_results['final_capital']
        total_return = (final_value - initial_value) / initial_value
        
        # 时间序列收益
        portfolio_values = [p['total_value'] for p in portfolio_history]
        portfolio_returns = np.diff(portfolio_values) / portfolio_values[:-1]
        
        # 基准比较（买入持有策略）
        buy_hold_return = (prices[-1] - prices[0]) / prices[0]
        
        # 风险指标
        volatility = np.std(portfolio_returns) * np.sqrt(252) if len(portfolio_returns) > 1 else 0  # 年化波动率
        
        # 夏普比率 (假设无风险利率为0)
        sharpe_ratio = (total_return * 252) / volatility if volatility > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(portfolio_values)
        drawdown = (peak - portfolio_values) / peak
        max_drawdown = np.max(drawdown)
        
        return {
            'total_return': total_return,
            'buy_hold_return': buy_hold_return,
            'excess_return': total_return - buy_hold_return,
            'total_trades': total_trades,
            'win_rate': win_rate,
            'avg_return_per_trade': avg_return_per_trade,
            'best_trade': best_trade,
            'worst_trade': worst_trade,
            'volatility': volatility,
            'sharpe_ratio': sharpe_ratio,
            'max_drawdown': max_drawdown,
            'final_capital': final_value,
            'profit_loss': final_value - initial_value
        }

class BacktestVisualizer:
    """回测结果可视化"""
    
    def create_backtest_report(self, backtest_result: Dict, save_plots: bool = False):
        """创建完整的回测报告"""
        
        if not backtest_result:
            print("No backtest results to display")
            return
        
        symbol = backtest_result['symbol']
        performance = backtest_result['performance']
        
        print(f"\n{'='*80}")
        print(f"TET交易系统回测报告 - {symbol}")
        print(f"{'='*80}")
        
        print(f"回测期间: {backtest_result['days']} 天")
        print(f"时间框架: {backtest_result['timeframe']}")
        print(f"数据点数: {backtest_result['data_points']}")
        print(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        print(f"\n📈 收益表现:")
        print(f"总收益率: {performance['total_return']:.2%}")
        print(f"买入持有收益率: {performance['buy_hold_return']:.2%}")
        print(f"超额收益: {performance['excess_return']:.2%}")
        print(f"最终资金: ${performance['final_capital']:.2f}")
        print(f"盈亏: ${performance['profit_loss']:.2f}")
        
        print(f"\n📊 交易统计:")
        print(f"总交易次数: {performance['total_trades']}")
        print(f"胜率: {performance['win_rate']:.1%}")
        print(f"平均单笔收益: {performance['avg_return_per_trade']:.2%}")
        print(f"最佳交易: {performance['best_trade']:.2%}")
        print(f"最差交易: {performance['worst_trade']:.2%}")
        
        print(f"\n⚠️ 风险指标:")
        print(f"年化波动率: {performance['volatility']:.2%}")
        print(f"夏普比率: {performance['sharpe_ratio']:.3f}")
        print(f"最大回撤: {performance['max_drawdown']:.2%}")
        
        # 创建图表
        self.plot_backtest_results(backtest_result, save_plots)
    
    def plot_backtest_results(self, backtest_result: Dict, save_plots: bool = False):
        """绘制回测结果图表"""
        
        portfolio_history = backtest_result['portfolio_history']
        trades = backtest_result['trades']
        
        if not portfolio_history:
            return
        
        df = pd.DataFrame(portfolio_history)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        fig, axes = plt.subplots(3, 1, figsize=(15, 12))
        
        # 1. 组合价值 vs 价格
        ax1 = axes[0]
        ax1_twin = ax1.twinx()
        
        ax1.plot(df['timestamp'], df['total_value'], 'b-', linewidth=2, label='组合价值')
        ax1.axhline(y=backtest_result['performance']['final_capital'], color='b', linestyle='--', alpha=0.5)
        
        ax1_twin.plot(df['timestamp'], df['price'], 'gray', alpha=0.7, label='价格')
        
        # 标记买卖点
        for trade in trades:
            entry_time = pd.to_datetime(trade['entry_time'])
            exit_time = pd.to_datetime(trade['exit_time'])
            
            ax1_twin.scatter(entry_time, trade['entry_price'], color='green', marker='^', s=100, alpha=0.7)
            ax1_twin.scatter(exit_time, trade['exit_price'], color='red', marker='v', s=100, alpha=0.7)
        
        ax1.set_ylabel('组合价值 ($)')
        ax1_twin.set_ylabel('价格 ($)')
        ax1.set_title(f'{backtest_result["symbol"]} - 组合价值与交易点')
        ax1.legend(loc='upper left')
        ax1_twin.legend(loc='upper right')
        ax1.grid(True, alpha=0.3)
        
        # 2. 时机指标与信号
        ax2 = axes[1]
        ax2.plot(df['timestamp'], df['timing_value'], 'purple', linewidth=1, label='时机指标')
        ax2.axhline(y=1.0, color='green', linestyle='--', alpha=0.5, label='买入线')
        ax2.axhline(y=-1.0, color='red', linestyle='--', alpha=0.5, label='卖出线')
        ax2.fill_between(df['timestamp'], 1.0, 2.0, alpha=0.1, color='green')
        ax2.fill_between(df['timestamp'], -2.0, -1.0, alpha=0.1, color='red')
        
        # 用颜色标记信号类型
        colors = {'STRONG_BUY': 'darkgreen', 'BUY': 'green', 'HOLD': 'gray', 
                 'SELL': 'orange', 'STRONG_SELL': 'red'}
        
        for signal_type, color in colors.items():
            mask = df['signal_type'] == signal_type
            if mask.any():
                ax2.scatter(df[mask]['timestamp'], df[mask]['timing_value'], 
                          c=color, alpha=0.6, s=20, label=signal_type)
        
        ax2.set_ylabel('时机指标')
        ax2.set_title('时机指标与交易信号')
        ax2.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax2.grid(True, alpha=0.3)
        
        # 3. 收益对比
        ax3 = axes[2]
        
        # 计算累计收益
        initial_value = backtest_result['portfolio_history'][0]['total_value']
        strategy_returns = [(v - initial_value) / initial_value for v in df['total_value']]
        
        initial_price = df['price'].iloc[0]
        buy_hold_returns = [(p - initial_price) / initial_price for p in df['price']]
        
        ax3.plot(df['timestamp'], strategy_returns, 'b-', linewidth=2, label='TET策略')
        ax3.plot(df['timestamp'], buy_hold_returns, 'gray', alpha=0.7, label='买入持有')
        
        ax3.set_ylabel('累计收益率')
        ax3.set_xlabel('时间')
        ax3.set_title('策略收益对比')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 格式化Y轴为百分比
        ax3.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: '{:.1%}'.format(y)))
        
        plt.tight_layout()
        
        if save_plots:
            filename = f"backtest_{backtest_result['symbol'].replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"图表已保存: {filename}")
        
        plt.show()

async def main():
    parser = argparse.ArgumentParser(description='TET交易系统回测')
    parser.add_argument('--symbol', default='600519', help='A股标的代码（如 600519 贵州茅台）')
    parser.add_argument('--days', type=int, default=90, help='回测天数')
    parser.add_argument('--timeframe', default='daily', choices=['1m', '5m', '15m', '30m', '60', 'daily'], help='时间框架')
    parser.add_argument('--capital', type=float, default=10000, help='初始资金')
    parser.add_argument('--max-position', type=float, default=0.8, help='最大仓位比例')
    parser.add_argument('--stop-loss', type=float, default=0.08, help='止损比例')
    parser.add_argument('--take-profit', type=float, default=0.20, help='止盈比例')
    parser.add_argument('--save-plots', action='store_true', help='保存图表')
    parser.add_argument('--verbose', action='store_true', help='详细输出')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 创建交易系统
    trading_system = TETTradingSystem(
        initial_capital=args.capital,
        max_position_size=args.max_position,
        stop_loss=args.stop_loss,
        take_profit=args.take_profit
    )
    
    # 创建回测器
    backtester = TETBacktester(trading_system)
    
    try:
        # 运行回测
        logger.info(f"Starting backtest for {args.symbol}")
        result = await backtester.run_backtest(args.symbol, args.days, args.timeframe)
        
        if not result:
            logger.error("Backtest failed")
            return 1
        
        # 创建可视化报告
        visualizer = BacktestVisualizer()
        visualizer.create_backtest_report(result, args.save_plots)
        
        # 保存详细结果
        output_file = f"backtest_result_{args.symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        # 转换numpy类型为Python原生类型以便JSON序列化
        def convert_numpy_types(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, pd.Timestamp):
                return obj.isoformat()
            return obj
        
        result_copy = json.loads(json.dumps(result, default=convert_numpy_types))
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result_copy, f, ensure_ascii=False, indent=2)
        
        logger.info(f"详细结果已保存: {output_file}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Backtest failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)