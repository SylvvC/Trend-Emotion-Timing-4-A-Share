#!/usr/bin/env python3
"""
Enhanced TET Trading System Backtest with Dynamic Risk Management
使用ATR动态止损和SAR跟踪止盈的TET交易系统回测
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

class EnhancedTETTradingSystem:
    """增强版TET交易系统 - 使用动态风险管理"""
    
    def __init__(self, initial_capital: float = 10000.0, 
                 max_position_size: float = 0.8,
                 atr_stop_multiplier: float = 2.0,
                 profit_threshold: float = 0.20):
        """
        初始化增强版交易系统
        
        Args:
            initial_capital: 初始资金
            max_position_size: 最大仓位比例
            atr_stop_multiplier: ATR止损倍数 (默认2倍ATR)
            profit_threshold: 利润阈值，超过此值全部获利了结 (默认20%)
        """
        self.initial_capital = initial_capital
        self.max_position_size = max_position_size
        self.atr_stop_multiplier = atr_stop_multiplier
        self.profit_threshold = profit_threshold
        
        # 交易规则参数
        self.strong_signal_threshold = 1.5
        self.weak_signal_threshold = 1.0
        self.confidence_threshold = 0.75
        
        # 仓位管理 - 同原系统
        self.position_sizes = {
            'STRONG_BUY': 0.8,
            'BUY': 0.5,
            'STRONG_SELL': 0.0,
            'SELL': 0.2,
            'HOLD': None
        }
    
    def calculate_position_size(self, signal_type: str, timing_value: float, 
                              current_capital: float, current_position: float) -> float:
        """计算目标仓位大小"""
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
        """判断是否应该入场 - 同原系统逻辑"""
        if signal_type not in ['BUY', 'STRONG_BUY']:
            return False
        if confidence < self.confidence_threshold:
            return False
        if abs(timing_value) < self.weak_signal_threshold:
            return False
        return current_position < self.initial_capital * 0.1
    
    def calculate_atr_stop_loss(self, entry_price: float, atr_value: float, position_type: str = 'LONG') -> float:
        """
        计算基于ATR的动态止损价格
        
        Args:
            entry_price: 入场价格
            atr_value: 当前ATR值
            position_type: 仓位类型 ('LONG' or 'SHORT')
            
        Returns:
            止损价格
        """
        if position_type == 'LONG':
            return entry_price - (atr_value * self.atr_stop_multiplier)
        else:  # SHORT
            return entry_price + (atr_value * self.atr_stop_multiplier)
    
    def should_exit_trade_enhanced(self, signal_type: str, timing_value: float,
                                 entry_price: float, current_price: float, 
                                 atr_stop_price: float, sar_price: float,
                                 position_in_profit: bool) -> Tuple[bool, str]:
        """
        增强版出场判断逻辑
        
        Args:
            signal_type: 当前信号类型
            timing_value: 时机指标值
            entry_price: 入场价格
            current_price: 当前价格
            atr_stop_price: ATR止损价格
            sar_price: SAR跟踪价格
            position_in_profit: 仓位是否盈利
            
        Returns:
            (是否出场, 出场原因)
        """
        # 计算收益率
        return_pct = (current_price - entry_price) / entry_price
        
        # 1. ATR止损 (硬止损，始终生效)
        if current_price <= atr_stop_price:
            return True, "ATR_STOP_LOSS"
        
        # 2. 利润超过20%，全部获利了结
        if return_pct >= self.profit_threshold:
            return True, "PROFIT_THRESHOLD"
        
        # 3. 如果已盈利，使用SAR跟踪止盈
        if position_in_profit and current_price <= sar_price:
            return True, "SAR_TRAILING_STOP"
        
        # 4. 信号转为卖出
        if signal_type in ['SELL', 'STRONG_SELL']:
            return True, "SIGNAL_EXIT"
        
        # 5. 时机指标转负且较强
        if timing_value < -self.weak_signal_threshold:
            return True, "TIMING_EXIT"
        
        return False, ""

class EnhancedTETBacktester:
    """增强版TET回测器"""
    
    def __init__(self, trading_system: EnhancedTETTradingSystem):
        self.trading_system = trading_system
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
    
    async def run_enhanced_backtest(self, symbol: str, days: int, timeframe: str = '1h') -> Dict:
        """运行增强版回测"""
        logger.info(f"Starting enhanced backtest for {symbol} over {days} days with {timeframe} timeframe")
        
        async with CryptoDataProcessor() as processor:
            data = await processor.fetch_historical_data(symbol, days, timeframe)
            
            if data.empty:
                logger.error(f"No data received for {symbol}")
                return None
            
            logger.info(f"Received {len(data)} data points from {data.index[0]} to {data.index[-1]}")
            
            # 处理数据
            processed_data = processor.process_market_data(data)
            
            # 计算所有需要的指标
            prices = processed_data['close']
            high = processed_data['high']
            low = processed_data['low']
            datetime_index = processed_data['datetime']
            
            # TET指标
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            
            # 风险管理指标
            atr = self.ti.calculate_atr(high, low, prices)
            sar, sar_trend = self.ti.calculate_parabolic_sar(high, low, prices)
            
            # 生成交易信号
            signals = self._generate_trading_signals(
                timing_indicator, anchored_trend, emotion_index, datetime_index
            )
            
            # 执行增强版回测
            backtest_results = self._simulate_enhanced_trading(
                signals, prices, high, low, datetime_index, atr, sar
            )
            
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
                'performance': performance_metrics,
                'risk_management': {
                    'atr_stop_multiplier': self.trading_system.atr_stop_multiplier,
                    'profit_threshold': self.trading_system.profit_threshold
                }
            }
    
    def _generate_trading_signals(self, timing_indicator: np.ndarray, 
                                anchored_trend: np.ndarray, emotion_index: np.ndarray,
                                datetime_index: pd.Index) -> List[Dict]:
        """生成交易信号 - 同原系统"""
        signals = []
        
        for i in range(len(timing_indicator)):
            if np.isnan(timing_indicator[i]):
                continue
                
            timing_val = timing_indicator[i]
            trend_val = anchored_trend[i] if not np.isnan(anchored_trend[i]) else 0
            emotion_val = emotion_index[i] if not np.isnan(emotion_index[i]) else 0
            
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
    
    def _simulate_enhanced_trading(self, signals: List[Dict], prices: np.ndarray,
                                 high: np.ndarray, low: np.ndarray,
                                 datetime_index: pd.Index, atr: np.ndarray, 
                                 sar: np.ndarray) -> Dict:
        """增强版交易模拟"""
        
        # 初始状态
        capital = self.trading_system.initial_capital
        position_shares = 0.0
        entry_price = 0.0
        entry_time = None
        atr_stop_price = 0.0
        
        trades = []
        portfolio_history = []
        
        for signal in signals:
            i = signal['index']
            current_price = prices[i]
            current_time = signal['timestamp']
            current_atr = atr[i] if not np.isnan(atr[i]) else 0
            current_sar = sar[i] if not np.isnan(sar[i]) else current_price
            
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
                'timing_value': signal['timing_value'],
                'atr_value': current_atr,
                'sar_value': current_sar,
                'atr_stop_price': atr_stop_price if position_shares > 0 else np.nan
            })
            
            # 如果有持仓，检查是否需要出场
            if position_shares > 0:
                position_in_profit = current_price > entry_price
                
                should_exit, exit_reason = self.trading_system.should_exit_trade_enhanced(
                    signal['signal_type'], signal['timing_value'], 
                    entry_price, current_price, atr_stop_price, current_sar, position_in_profit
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
                        'exit_reason': exit_reason,
                        'atr_stop_price': atr_stop_price,
                        'days_held': (current_time - entry_time).days if entry_time else 0
                    })
                    
                    position_shares = 0.0
                    entry_price = 0.0
                    entry_time = None
                    atr_stop_price = 0.0
                    
                    logger.info(f"Exit trade at {current_time}: {exit_reason}, Return: {trade_return:.2%}")
            
            # 检查是否需要入场
            if position_shares == 0 and self.trading_system.should_enter_trade(
                signal['signal_type'], signal['timing_value'], 
                signal['confidence'], 0
            ):
                # 计算买入金额
                target_position_value = self.trading_system.calculate_position_size(
                    signal['signal_type'], signal['timing_value'], capital, 0
                )
                
                if target_position_value > 100 and current_atr > 0:  # 确保ATR可用
                    buy_amount = min(target_position_value, capital * 0.99)
                    position_shares = buy_amount / current_price
                    capital -= buy_amount
                    entry_price = current_price
                    entry_time = current_time
                    
                    # 计算ATR止损价格
                    atr_stop_price = self.trading_system.calculate_atr_stop_loss(
                        entry_price, current_atr, 'LONG'
                    )
                    
                    logger.info(f"Enter trade at {current_time}: {signal['signal_type']}, "
                              f"Price: ${current_price:.2f}, Amount: ${buy_amount:.2f}, "
                              f"ATR Stop: ${atr_stop_price:.2f}")
        
        # 处理最后持仓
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
                'exit_reason': 'END_OF_BACKTEST',
                'atr_stop_price': atr_stop_price,
                'days_held': (datetime_index[-1] - entry_time).days if entry_time else 0
            })
        
        return {
            'trades': trades,
            'portfolio_history': portfolio_history,
            'final_capital': capital
        }
    
    def _calculate_performance_metrics(self, backtest_results: Dict, prices: np.ndarray) -> Dict:
        """计算性能指标 - 同原系统但增加风险管理统计"""
        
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
        
        # 基准比较
        buy_hold_return = (prices[-1] - prices[0]) / prices[0]
        
        # 时间序列收益
        portfolio_values = [p['total_value'] for p in portfolio_history]
        portfolio_returns = np.diff(portfolio_values) / portfolio_values[:-1]
        
        # 风险指标
        volatility = np.std(portfolio_returns) * np.sqrt(252) if len(portfolio_returns) > 1 else 0
        sharpe_ratio = (total_return * 252) / volatility if volatility > 0 else 0
        
        # 最大回撤
        peak = np.maximum.accumulate(portfolio_values)
        drawdown = (peak - portfolio_values) / peak
        max_drawdown = np.max(drawdown)
        
        # 风险管理统计
        exit_reasons = [t['exit_reason'] for t in trades]
        exit_reason_counts = pd.Series(exit_reasons).value_counts().to_dict()
        
        # 持仓时间统计
        holding_days = [t['days_held'] for t in trades if 'days_held' in t]
        avg_holding_days = np.mean(holding_days) if holding_days else 0
        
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
            'profit_loss': final_value - initial_value,
            'exit_reason_counts': exit_reason_counts,
            'avg_holding_days': avg_holding_days
        }

class EnhancedBacktestVisualizer:
    """增强版回测结果可视化"""
    
    def create_enhanced_backtest_report(self, backtest_result: Dict, save_plots: bool = False):
        """创建增强版回测报告"""
        
        if not backtest_result:
            print("No backtest results to display")
            return
        
        symbol = backtest_result['symbol']
        performance = backtest_result['performance']
        risk_mgmt = backtest_result['risk_management']
        
        print(f"\n{'='*80}")
        print(f"增强版TET交易系统回测报告 - {symbol}")
        print(f"{'='*80}")
        
        print(f"回测期间: {backtest_result['days']} 天")
        print(f"时间框架: {backtest_result['timeframe']}")
        print(f"数据点数: {backtest_result['data_points']}")
        print(f"ATR止损倍数: {risk_mgmt['atr_stop_multiplier']}")
        print(f"利润阈值: {risk_mgmt['profit_threshold']:.1%}")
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
        print(f"平均持仓天数: {performance['avg_holding_days']:.1f}")
        
        print(f"\n⚠️ 风险指标:")
        print(f"年化波动率: {performance['volatility']:.2%}")
        print(f"夏普比率: {performance['sharpe_ratio']:.3f}")
        print(f"最大回撤: {performance['max_drawdown']:.2%}")
        
        print(f"\n🛡️ 风险管理统计:")
        for reason, count in performance['exit_reason_counts'].items():
            print(f"  {reason}: {count} 次")
        
        # 创建增强版图表
        self.plot_enhanced_backtest_results(backtest_result, save_plots)
    
    def plot_enhanced_backtest_results(self, backtest_result: Dict, save_plots: bool = False):
        """绘制增强版回测结果图表"""
        
        portfolio_history = backtest_result['portfolio_history']
        trades = backtest_result['trades']
        
        if not portfolio_history:
            return
        
        df = pd.DataFrame(portfolio_history)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        fig, axes = plt.subplots(4, 1, figsize=(15, 16))
        
        # 1. 组合价值 vs 价格 + ATR止损线
        ax1 = axes[0]
        ax1_twin = ax1.twinx()
        
        ax1.plot(df['timestamp'], df['total_value'], 'b-', linewidth=2, label='组合价值')
        ax1.axhline(y=backtest_result['performance']['final_capital'], color='b', linestyle='--', alpha=0.5)
        
        ax1_twin.plot(df['timestamp'], df['price'], 'gray', alpha=0.7, label='价格')
        
        # 绘制ATR止损线 (只在有持仓时)
        atr_stops = df['atr_stop_price'].dropna()
        if not atr_stops.empty:
            ax1_twin.plot(df[df['atr_stop_price'].notna()]['timestamp'], 
                         df[df['atr_stop_price'].notna()]['atr_stop_price'], 
                         'red', alpha=0.5, linestyle=':', label='ATR止损线')
        
        # 标记买卖点
        for trade in trades:
            entry_time = pd.to_datetime(trade['entry_time'])
            exit_time = pd.to_datetime(trade['exit_time'])
            
            ax1_twin.scatter(entry_time, trade['entry_price'], color='green', marker='^', s=100, alpha=0.7)
            
            # 根据出场原因使用不同颜色
            exit_color = {
                'ATR_STOP_LOSS': 'red',
                'SAR_TRAILING_STOP': 'orange', 
                'PROFIT_THRESHOLD': 'gold',
                'SIGNAL_EXIT': 'purple',
                'TIMING_EXIT': 'brown',
                'END_OF_BACKTEST': 'gray'
            }.get(trade['exit_reason'], 'red')
            
            ax1_twin.scatter(exit_time, trade['exit_price'], color=exit_color, marker='v', s=100, alpha=0.7)
        
        ax1.set_ylabel('组合价值 ($)')
        ax1_twin.set_ylabel('价格 ($)')
        ax1.set_title(f'{backtest_result["symbol"]} - 增强版组合价值与动态止损')
        ax1.legend(loc='upper left')
        ax1_twin.legend(loc='upper right')
        ax1.grid(True, alpha=0.3)
        
        # 2. SAR指标
        ax2 = axes[1]
        ax2.plot(df['timestamp'], df['price'], 'black', linewidth=1, label='价格')
        ax2.scatter(df['timestamp'], df['sar_value'], c='blue', s=10, alpha=0.6, label='SAR')
        
        ax2.set_ylabel('价格 ($)')
        ax2.set_title('抛物线SAR跟踪止盈')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # 3. ATR指标
        ax3 = axes[2]
        ax3.plot(df['timestamp'], df['atr_value'], 'orange', linewidth=1, label='ATR值')
        ax3.fill_between(df['timestamp'], 0, df['atr_value'], alpha=0.3, color='orange')
        
        ax3.set_ylabel('ATR值')
        ax3.set_title('平均真实范围 (ATR)')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # 4. 收益对比
        ax4 = axes[3]
        
        initial_value = backtest_result['portfolio_history'][0]['total_value']
        strategy_returns = [(v - initial_value) / initial_value for v in df['total_value']]
        
        initial_price = df['price'].iloc[0]
        buy_hold_returns = [(p - initial_price) / initial_price for p in df['price']]
        
        ax4.plot(df['timestamp'], strategy_returns, 'b-', linewidth=2, label='增强版TET策略')
        ax4.plot(df['timestamp'], buy_hold_returns, 'gray', alpha=0.7, label='买入持有')
        
        ax4.set_ylabel('累计收益率')
        ax4.set_xlabel('时间')
        ax4.set_title('策略收益对比')
        ax4.legend()
        ax4.grid(True, alpha=0.3)
        ax4.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: '{:.1%}'.format(y)))
        
        plt.tight_layout()
        
        if save_plots:
            filename = f"enhanced_backtest_{backtest_result['symbol'].replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            plt.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"增强版图表已保存: {filename}")
        
        plt.show()

async def main():
    parser = argparse.ArgumentParser(description='增强版TET交易系统回测')
    parser.add_argument('--symbol', default='600519', help='A股标的代码（如 600519 贵州茅台）')
    parser.add_argument('--days', type=int, default=90, help='回测天数')
    parser.add_argument('--timeframe', default='daily', choices=['1m', '5m', '15m', '30m', '60', 'daily'], help='时间框架')
    parser.add_argument('--capital', type=float, default=10000, help='初始资金')
    parser.add_argument('--max-position', type=float, default=0.8, help='最大仓位比例')
    parser.add_argument('--atr-multiplier', type=float, default=2.0, help='ATR止损倍数')
    parser.add_argument('--profit-threshold', type=float, default=0.20, help='利润阈值')
    parser.add_argument('--save-plots', action='store_true', help='保存图表')
    parser.add_argument('--verbose', action='store_true', help='详细输出')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 创建增强版交易系统
    trading_system = EnhancedTETTradingSystem(
        initial_capital=args.capital,
        max_position_size=args.max_position,
        atr_stop_multiplier=args.atr_multiplier,
        profit_threshold=args.profit_threshold
    )
    
    # 创建增强版回测器
    backtester = EnhancedTETBacktester(trading_system)
    
    try:
        # 运行增强版回测
        logger.info(f"Starting enhanced backtest for {args.symbol}")
        result = await backtester.run_enhanced_backtest(args.symbol, args.days, args.timeframe)
        
        if not result:
            logger.error("Enhanced backtest failed")
            return 1
        
        # 创建增强版可视化报告
        visualizer = EnhancedBacktestVisualizer()
        visualizer.create_enhanced_backtest_report(result, args.save_plots)
        
        # 保存详细结果
        output_file = f"enhanced_backtest_result_{args.symbol.replace('/', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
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
        
        logger.info(f"增强版详细结果已保存: {output_file}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Enhanced backtest failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)