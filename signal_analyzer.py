#!/usr/bin/env python3
"""
Signal Analysis and Backtesting Tool
Analyze historical performance of TET signals
"""

import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
from typing import Dict, List
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

class SignalAnalyzer:
    """Analyze performance of TET signals"""
    
    def __init__(self, history_file: str = 'signal_history.json'):
        self.history_file = history_file
        self.load_history()
    
    def load_history(self):
        """Load signal history from file"""
        try:
            with open(self.history_file, 'r') as f:
                self.history = json.load(f)
            print(f"加载了 {len(self.history)} 个币种的历史信号")
        except FileNotFoundError:
            self.history = {}
            print("未找到历史信号文件，从空开始")
    
    def analyze_symbol_performance(self, symbol: str) -> Dict:
        """Analyze performance for a specific symbol"""
        
        if symbol not in self.history:
            return None
        
        signals = self.history[symbol]
        if len(signals) < 2:
            return None
        
        df = pd.DataFrame(signals)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        # Calculate signal statistics
        signal_counts = df['signal_type'].value_counts()
        
        # Calculate signal changes
        df['signal_changed'] = df['signal_type'] != df['signal_type'].shift(1)
        signal_changes = df[df['signal_changed']]
        
        # Simple performance calculation (if we have price data)
        returns = []
        if 'price' in df.columns:
            for i in range(1, len(signal_changes)):
                prev_signal = signal_changes.iloc[i-1]
                curr_signal = signal_changes.iloc[i]
                
                if prev_signal['signal_type'] in ['BUY', 'STRONG_BUY']:
                    ret = (curr_signal['price'] - prev_signal['price']) / prev_signal['price']
                    returns.append(ret)
                elif prev_signal['signal_type'] in ['SELL', 'STRONG_SELL']:
                    ret = (prev_signal['price'] - curr_signal['price']) / prev_signal['price']
                    returns.append(ret)
        
        # Calculate metrics
        total_return = sum(returns) if returns else 0
        win_rate = len([r for r in returns if r > 0]) / len(returns) if returns else 0
        avg_return = np.mean(returns) if returns else 0
        
        return {
            'symbol': symbol,
            'total_signals': len(signals),
            'signal_changes': len(signal_changes),
            'signal_counts': signal_counts.to_dict(),
            'total_return': total_return,
            'win_rate': win_rate,
            'avg_return_per_trade': avg_return,
            'num_trades': len(returns),
            'latest_signal': signals[-1]['signal_type'] if signals else None,
            'latest_timestamp': signals[-1]['timestamp'] if signals else None
        }
    
    def generate_portfolio_report(self) -> Dict:
        """Generate portfolio-wide performance report"""
        
        all_results = {}
        portfolio_metrics = {
            'total_symbols': 0,
            'active_symbols': 0,
            'current_signals': {'STRONG_BUY': 0, 'BUY': 0, 'HOLD': 0, 'SELL': 0, 'STRONG_SELL': 0},
            'total_trades': 0,
            'avg_win_rate': 0,
            'symbols_with_positive_return': 0
        }
        
        for symbol in self.history:
            result = self.analyze_symbol_performance(symbol)
            if result:
                all_results[symbol] = result
                portfolio_metrics['total_symbols'] += 1
                
                if result['latest_signal']:
                    portfolio_metrics['active_symbols'] += 1
                    if result['latest_signal'] in portfolio_metrics['current_signals']:
                        portfolio_metrics['current_signals'][result['latest_signal']] += 1
                
                portfolio_metrics['total_trades'] += result['num_trades']
                
                if result['win_rate'] > 0:
                    portfolio_metrics['avg_win_rate'] += result['win_rate']
                
                if result['total_return'] > 0:
                    portfolio_metrics['symbols_with_positive_return'] += 1
        
        if portfolio_metrics['total_symbols'] > 0:
            portfolio_metrics['avg_win_rate'] /= portfolio_metrics['total_symbols']
        
        return {
            'individual_results': all_results,
            'portfolio_metrics': portfolio_metrics,
            'generated_at': datetime.now().isoformat()
        }
    
    def print_report(self, report: Dict):
        """Print formatted report to console"""
        
        print("\n" + "="*80)
        print("TET信号分析报告")
        print("="*80)
        
        metrics = report['portfolio_metrics']
        
        print(f"监控币种数量: {metrics['total_symbols']}")
        print(f"活跃币种数量: {metrics['active_symbols']}")
        print(f"总交易次数: {metrics['total_trades']}")
        print(f"平均胜率: {metrics['avg_win_rate']:.1%}")
        print(f"盈利币种数: {metrics['symbols_with_positive_return']}")
        
        print(f"\n当前信号分布:")
        for signal_type, count in metrics['current_signals'].items():
            if count > 0:
                print(f"  {signal_type}: {count}")
        
        print(f"\n个股表现 (按总收益率排序):")
        print("-"*80)
        print(f"{'币种':<15} {'最新信号':<12} {'交易次数':<8} {'胜率':<8} {'总收益':<10} {'最后更新'}")
        print("-"*80)
        
        # Sort by total return
        sorted_results = sorted(
            report['individual_results'].items(),
            key=lambda x: x[1]['total_return'], 
            reverse=True
        )
        
        for symbol, result in sorted_results[:20]:  # Top 20
            latest_time = pd.to_datetime(result['latest_timestamp']).strftime('%m-%d %H:%M') if result['latest_timestamp'] else 'N/A'
            print(f"{symbol:<15} {result['latest_signal'] or 'N/A':<12} "
                  f"{result['num_trades']:<8} {result['win_rate']:<7.1%} "
                  f"{result['total_return']:<9.1%} {latest_time}")
    
    def create_performance_chart(self, symbol: str):
        """Create performance chart for a symbol"""
        
        if symbol not in self.history:
            print(f"没有找到 {symbol} 的历史数据")
            return
        
        signals = self.history[symbol]
        df = pd.DataFrame(signals)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
        
        fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 10))
        
        # Price chart
        ax1.plot(df['timestamp'], df['price'], label='Price', linewidth=2)
        
        # Color code by signal type
        colors = {'STRONG_BUY': 'darkgreen', 'BUY': 'green', 'HOLD': 'gray', 
                 'SELL': 'red', 'STRONG_SELL': 'darkred'}
        
        for signal_type, color in colors.items():
            mask = df['signal_type'] == signal_type
            if mask.any():
                ax1.scatter(df[mask]['timestamp'], df[mask]['price'], 
                           c=color, alpha=0.7, s=50, label=signal_type)
        
        ax1.set_title(f'{symbol} - 价格与信号')
        ax1.set_ylabel('价格 (USDT)')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Timing indicator chart
        ax2.plot(df['timestamp'], df['timing_value'], label='Timing Indicator', linewidth=2)
        ax2.axhline(y=1.0, color='green', linestyle='--', alpha=0.7, label='买入线')
        ax2.axhline(y=-1.0, color='red', linestyle='--', alpha=0.7, label='卖出线')
        ax2.fill_between(df['timestamp'], 1.0, 2.0, alpha=0.2, color='green')
        ax2.fill_between(df['timestamp'], -2.0, -1.0, alpha=0.2, color='red')
        ax2.set_ylabel('时机指标')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        # Confidence chart
        ax3.bar(df['timestamp'], df['confidence'], alpha=0.6, 
                color=[colors.get(st, 'gray') for st in df['signal_type']])
        ax3.set_ylabel('信心度 (%)')
        ax3.set_xlabel('时间')
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.show()

def main():
    """Main function"""
    
    analyzer = SignalAnalyzer()
    
    if len(sys.argv) > 1:
        # Analyze specific symbol
        symbol = sys.argv[1].upper()
        if not symbol.endswith('/USDT'):
            symbol += '/USDT'
        
        print(f"分析 {symbol} 的信号表现...")
        result = analyzer.analyze_symbol_performance(symbol)
        
        if result:
            print(f"\n{symbol} 信号分析:")
            print(f"总信号数: {result['total_signals']}")
            print(f"信号变化次数: {result['signal_changes']}")
            print(f"交易次数: {result['num_trades']}")
            print(f"胜率: {result['win_rate']:.1%}")
            print(f"总收益率: {result['total_return']:.1%}")
            print(f"最新信号: {result['latest_signal']}")
            
            # Show chart
            analyzer.create_performance_chart(symbol)
        else:
            print(f"没有找到 {symbol} 的数据")
    
    else:
        # Generate portfolio report
        print("生成投资组合报告...")
        report = analyzer.generate_portfolio_report()
        analyzer.print_report(report)

if __name__ == "__main__":
    main()