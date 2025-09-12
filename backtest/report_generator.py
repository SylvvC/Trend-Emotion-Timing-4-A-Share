#!/usr/bin/env python3
"""
Report Generator for Signal Backtesting
Generates console reports and visualization charts
"""

import os
import logging
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from pathlib import Path

logger = logging.getLogger(__name__)

class ReportGenerator:
    """
    报告生成器 - 生成控制台报告和可视化图表
    """
    
    def __init__(self, plots_dir: str = 'plots'):
        self.plots_dir = Path(plots_dir)
        self.plots_dir.mkdir(exist_ok=True)
        
        # 设置matplotlib使用英文，避免中文乱码
        plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']
        plt.rcParams['axes.unicode_minus'] = False
        
        # 设置绘图样式
        sns.set_style("whitegrid")
        plt.style.use('seaborn-v0_8')
        
    def print_console_report(self, performance_results: Dict[str, Dict], 
                           overall_stats: Dict, backtest_summary: Dict):
        """
        生成并打印控制台报告
        
        Args:
            performance_results: 表现分析结果
            overall_stats: 整体统计数据
            backtest_summary: 回测总结
        """
        print(f"\n{'='*80}")
        print(f"TET信号回测验证报告 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*80}")
        
        # 基本信息
        print(f"\n📊 基本信息:")
        print(f"监控币种总数: {backtest_summary['total_symbols']}")
        print(f"成功处理币种: {backtest_summary['successful_symbols']}")
        print(f"发现信号总数: {backtest_summary['total_signals']}")
        print(f"开仓条件: 置信度≥82% AND timing>1.66 (实盘标准)")
        
        if backtest_summary['date_range']['start']:
            print(f"数据时间范围: {backtest_summary['date_range']['start'].strftime('%Y-%m-%d')} "
                  f"到 {backtest_summary['date_range']['end'].strftime('%Y-%m-%d')}")
        
        # 信号分布
        print(f"\n🎯 信号分布:")
        print(f"强买信号: {backtest_summary['signals_by_type'].get('STRONG_BUY', 0)} 个")
        print(f"强卖信号: {backtest_summary['signals_by_type'].get('STRONG_SELL', 0)} 个")
        print(f"有信号币种: {backtest_summary['symbols_with_signals']}")
        print(f"平均信号数: {backtest_summary['average_signals_per_symbol']:.1f}")
        
        # 整体表现
        if overall_stats['overall_avg_returns']:
            print(f"\n📈 整体表现 (平均收益率):")
            for period, return_rate in overall_stats['overall_avg_returns'].items():
                win_rate = overall_stats['overall_win_rates'].get(period, 0)
                print(f"{period:>6}: {return_rate:+6.2f}% (胜率: {win_rate:5.1f}%)")
        
        # 稳定度分析  
        print(f"\n⭐ 稳定度分析:")
        print(f"平均稳定度评分: {overall_stats['avg_stability_score']:.2f}/10")
        stab_dist = overall_stats['stability_distribution']
        print(f"高稳定度 (7-10分): {stab_dist['high']} 个币种")
        print(f"中稳定度 (4-7分):  {stab_dist['medium']} 个币种")
        print(f"低稳定度 (0-4分):  {stab_dist['low']} 个币种")
        
        # 详细币种表现 - 显示各时间段最大收益率
        print(f"\n💰 详细币种表现:")
        print(f"{'币种':<12} | {'信号数':<6} | {'5m最大收益%':<10} | {'15m最大收益%':<11} | "
              f"{'30m最大收益%':<11} | {'1h最大收益%':<10} | {'2h最大收益%':<10} | {'最大回撤%':<9} | {'稳定度评分':<8}")
        print("-" * 105)
        
        # 按稳定度排序显示
        sorted_symbols = []
        for symbol, result in performance_results.items():
            if not result.get('error') and result.get('signal_count', 0) > 0:
                sorted_symbols.append((symbol, result))
        
        sorted_symbols.sort(key=lambda x: x[1].get('stability_score', 0), reverse=True)
        
        for symbol, result in sorted_symbols:
            perf = result.get('performance', {})
            returns = perf.get('avg_returns', {})
            
            # 格式化各时间段最大收益率数据
            max_returns = perf.get('avg_max_returns', {})
            
            max_ret_5m = max_returns.get('5m', 0)
            max_ret_15m = max_returns.get('15m', 0)
            max_ret_30m = max_returns.get('30m', 0)
            max_ret_1h = max_returns.get('60m', 0)
            max_ret_2h = max_returns.get('120m', 0)
            max_dd = perf.get('avg_max_drawdown', 0)
            stability = result.get('stability_score', 0)
            
            # 显示各时间段最大收益率
            print(f"{symbol:<12} | {result['signal_count']:^6} | "
                  f"{max_ret_5m:+9.2f} | {max_ret_15m:+10.2f} | {max_ret_30m:+10.2f} | "
                  f"{max_ret_1h:+9.2f} | {max_ret_2h:+9.2f} | {max_dd:+8.2f} | "
                  f"{stability:^7.1f}/10")
        
        # 风险提示
        print(f"\n⚠️  使用说明:")
        print("1. 此报告仅供参考，实际交易需要考虑滑点、手续费等因素")
        print("2. 历史表现不代表未来收益，请谨慎评估风险")
        print("3. 建议结合多个指标和人工判断进行交易决策")
        print("4. 稳定度评分基于信号一致性，分数越高表示策略越稳定")
        
        print(f"\n{'='*80}")
    
    def create_performance_overview_chart(self, overall_stats: Dict, filename: str = 'performance_overview.png'):
        """
        创建整体表现概览图表
        """
        try:
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 12))
            fig.suptitle('TET Signal Backtest - Performance Overview', fontsize=16, fontweight='bold')
            
            # 1. 平均收益率柱状图
            if overall_stats.get('overall_avg_returns'):
                periods = list(overall_stats['overall_avg_returns'].keys())
                returns = list(overall_stats['overall_avg_returns'].values())
                
                colors = ['green' if r > 0 else 'red' for r in returns]
                bars = ax1.bar(periods, returns, color=colors, alpha=0.7)
                ax1.set_title('Average Returns by Period', fontweight='bold')
                ax1.set_ylabel('Returns (%)')
                ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
                ax1.grid(True, alpha=0.3)
                
                # 添加数值标签
                for bar, value in zip(bars, returns):
                    height = bar.get_height()
                    ax1.text(bar.get_x() + bar.get_width()/2., height,
                            f'{value:+.2f}%', ha='center', 
                            va='bottom' if height > 0 else 'top')
            else:
                ax1.text(0.5, 0.5, 'No returns data', ha='center', va='center', 
                        transform=ax1.transAxes, fontsize=12)
                ax1.set_title('Average Returns by Period')
            
            # 2. 胜率柱状图
            if overall_stats.get('overall_win_rates'):
                periods = list(overall_stats['overall_win_rates'].keys())
                win_rates = list(overall_stats['overall_win_rates'].values())
                
                bars = ax2.bar(periods, win_rates, color='steelblue', alpha=0.7)
                ax2.set_title('Win Rate by Period', fontweight='bold')
                ax2.set_ylabel('Win Rate (%)')
                ax2.set_ylim(0, 100)
                ax2.axhline(y=50, color='red', linestyle='--', alpha=0.7, label='50% Baseline')
                ax2.grid(True, alpha=0.3)
                ax2.legend()
                
                # 添加数值标签
                for bar, value in zip(bars, win_rates):
                    height = bar.get_height()
                    ax2.text(bar.get_x() + bar.get_width()/2., height,
                            f'{value:.1f}%', ha='center', va='bottom')
            else:
                ax2.text(0.5, 0.5, 'No win rate data', ha='center', va='center',
                        transform=ax2.transAxes, fontsize=12)
                ax2.set_title('Win Rate by Period')
            
            # 3. 稳定度分布饼图
            stab_dist = overall_stats.get('stability_distribution', {})
            if sum(stab_dist.values()) > 0:
                labels = ['High Stability\n(7-10 pts)', 'Medium Stability\n(4-7 pts)', 'Low Stability\n(0-4 pts)']
                sizes = [stab_dist.get('high', 0), stab_dist.get('medium', 0), stab_dist.get('low', 0)]
                colors = ['green', 'orange', 'red']
                
                # 过滤零值
                non_zero_data = [(label, size, color) for label, size, color in zip(labels, sizes, colors) if size > 0]
                if non_zero_data:
                    labels, sizes, colors = zip(*non_zero_data)
                    
                    wedges, texts, autotexts = ax3.pie(sizes, labels=labels, colors=colors, 
                                                      autopct='%1.0f', startangle=90)
                    ax3.set_title('Stability Distribution', fontweight='bold')
                else:
                    ax3.text(0.5, 0.5, 'No stability data', ha='center', va='center')
            else:
                ax3.text(0.5, 0.5, 'No stability data', ha='center', va='center')
                ax3.set_title('Stability Distribution')
            
            # 4. 关键统计信息表格
            ax4.axis('off')
            stats_data = [
                ['Total Symbols Analyzed', f"{overall_stats.get('total_symbols', 0)}"],
                ['Symbols with Signals', f"{overall_stats.get('symbols_with_signals', 0)}"],
                ['Total Signal Count', f"{overall_stats.get('total_signals_analyzed', 0)}"],
                ['Avg Stability Score', f"{overall_stats.get('avg_stability_score', 0):.2f}/10"],
            ]
            
            table = ax4.table(cellText=stats_data, 
                             colLabels=['Metric', 'Value'],
                             cellLoc='center',
                             loc='center',
                             colWidths=[0.6, 0.4])
            table.auto_set_font_size(False)
            table.set_fontsize(12)
            table.scale(1, 2)
            
            # 设置表格样式
            for i, key in enumerate(table.get_celld().keys()):
                cell = table.get_celld()[key]
                if key[0] == 0:  # 表头
                    cell.set_facecolor('#4CAF50')
                    cell.set_text_props(weight='bold', color='white')
                else:
                    cell.set_facecolor('#f0f0f0' if key[0] % 2 == 0 else 'white')
            
            ax4.set_title('Key Statistics', fontweight='bold')
            
            plt.tight_layout()
            
            # 保存图表
            output_path = self.plots_dir / filename
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved performance overview chart: {output_path}")
            
            plt.show()
            plt.close()
            
        except Exception as e:
            logger.error(f"Error creating performance overview chart: {e}")
    
    def create_symbol_comparison_chart(self, performance_results: Dict[str, Dict], 
                                     filename: str = 'symbol_comparison.png'):
        """
        创建币种表现对比图表
        """
        try:
            # 筛选有效数据
            valid_data = []
            for symbol, result in performance_results.items():
                if not result.get('error') and result.get('signal_count', 0) > 0:
                    perf = result.get('performance', {})
                    returns = perf.get('avg_returns', {})
                    
                    # 获取各时间段最大收益
                    max_returns = perf.get('avg_max_returns', {})
                    
                    valid_data.append({
                        'symbol': symbol,
                        'signal_count': result['signal_count'],
                        'stability_score': result.get('stability_score', 0),
                        'return_5m': max_returns.get('5m', 0),      # 改为最大收益
                        'return_15m': max_returns.get('15m', 0),    # 改为最大收益
                        'return_30m': max_returns.get('30m', 0),    # 改为最大收益
                        'return_1h': max_returns.get('60m', 0),     # 改为最大收益
                        'return_2h': max_returns.get('120m', 0),    # 改为最大收益
                        'max_drawdown': perf.get('avg_max_drawdown', 0),
                        'max_return_1h': max_returns.get('60m', 0)  # 保持一致
                    })
            
            if not valid_data:
                logger.warning("No valid data for symbol comparison chart")
                return
            
            df = pd.DataFrame(valid_data)
            df = df.sort_values('stability_score', ascending=False)
            
            # 只显示前20个币种避免图表过于拥挤
            df = df.head(20)
            
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(18, 12))
            fig.suptitle('TET Signal Backtest - Symbol Performance Comparison (Sorted by Stability)', fontsize=16, fontweight='bold')
            
            # 1. 稳定度评分对比
            bars = ax1.barh(df['symbol'], df['stability_score'], 
                           color=plt.cm.RdYlGn(df['stability_score']/10))
            ax1.set_title('Stability Score Comparison', fontweight='bold')
            ax1.set_xlabel('Stability Score')
            ax1.grid(True, alpha=0.3)
            
            # 添加数值标签
            for i, bar in enumerate(bars):
                width = bar.get_width()
                ax1.text(width, bar.get_y() + bar.get_height()/2.,
                        f'{width:.1f}', ha='left', va='center', fontsize=8)
            
            # 2. 多时间段收益率热力图
            return_cols = ['return_5m', 'return_15m', 'return_30m', 'return_1h', 'return_2h']
            return_data = df[['symbol'] + return_cols].set_index('symbol')
            return_data.columns = ['5min', '15min', '30min', '1hour', '2hour']
            
            # 翻转顺序以匹配稳定度排序
            return_data = return_data.iloc[::-1]
            
            sns.heatmap(return_data, annot=True, fmt='.2f', cmap='RdYlGn', 
                       center=0, ax=ax2, cbar_kws={'label': 'Max Returns (%)'})
            ax2.set_title('Max Returns Heatmap by Time Period', fontweight='bold')
            ax2.set_xlabel('Time Period')
            ax2.set_ylabel('Symbol')
            
            # 3. 信号数量与稳定度关系散点图
            scatter = ax3.scatter(df['signal_count'], df['stability_score'], 
                                c=df['return_1h'], cmap='RdYlGn', 
                                s=100, alpha=0.7, edgecolors='black', linewidth=0.5)
            ax3.set_title('Signal Count vs Stability Score', fontweight='bold')
            ax3.set_xlabel('Signal Count')
            ax3.set_ylabel('Stability Score')
            ax3.grid(True, alpha=0.3)
            
            # 添加颜色条
            cbar = plt.colorbar(scatter, ax=ax3)
            cbar.set_label('1-hour Max Return (%)')
            
            # 添加币种标签
            for i, row in df.iterrows():
                ax3.annotate(row['symbol'], 
                           (row['signal_count'], row['stability_score']),
                           xytext=(5, 5), textcoords='offset points',
                           fontsize=8, alpha=0.8)
            
            # 4. 1小时最大收益 vs 最大回撤散点图
            scatter4 = ax4.scatter(df['max_drawdown'], df['max_return_1h'], 
                                  s=df['signal_count']*10, c=df['stability_score'], 
                                  cmap='RdYlGn', alpha=0.7, edgecolors='black', linewidth=0.5)
            ax4.set_title('1h Max Return vs Max Drawdown', fontweight='bold')
            ax4.set_xlabel('Max Drawdown (%)')
            ax4.set_ylabel('1h Max Return (%)')
            ax4.axhline(y=0, color='red', linestyle='--', alpha=0.7)
            ax4.axvline(x=0, color='red', linestyle='--', alpha=0.7)
            ax4.grid(True, alpha=0.3)
            
            # 添加颜色条
            cbar4 = plt.colorbar(scatter4, ax=ax4)
            cbar4.set_label('Stability Score')
            
            # 添加币种标签
            for i, row in df.iterrows():
                ax4.annotate(row['symbol'], 
                           (row['max_drawdown'], row['max_return_1h']),
                           xytext=(3, 3), textcoords='offset points',
                           fontsize=7, alpha=0.8)
            
            plt.tight_layout()
            
            # 保存图表
            output_path = self.plots_dir / filename
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved symbol comparison chart: {output_path}")
            
            plt.show()
            plt.close()
            
        except Exception as e:
            logger.error(f"Error creating symbol comparison chart: {e}")
    
    def create_time_analysis_chart(self, overall_stats: Dict, 
                                 filename: str = 'time_analysis.png'):
        """
        创建时间维度分析图表
        """
        try:
            if not overall_stats.get('overall_avg_returns') or not overall_stats.get('overall_win_rates'):
                logger.warning("Insufficient data for time analysis chart")
                return
            
            fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
            fig.suptitle('TET Signal Backtest - Time Dimension Analysis', fontsize=16, fontweight='bold')
            
            periods = list(overall_stats['overall_avg_returns'].keys())
            returns = list(overall_stats['overall_avg_returns'].values())
            win_rates = [overall_stats['overall_win_rates'].get(p, 0) for p in periods]
            
            # 1. 收益率趋势线
            ax1.plot(periods, returns, marker='o', linewidth=3, markersize=8, 
                    color='steelblue', label='Average Returns')
            ax1.fill_between(periods, returns, alpha=0.3, color='steelblue')
            ax1.set_title('Returns Trend Over Time', fontweight='bold')
            ax1.set_ylabel('Average Returns (%)')
            ax1.axhline(y=0, color='red', linestyle='--', alpha=0.7)
            ax1.grid(True, alpha=0.3)
            ax1.legend()
            
            # 添加数值标签
            for i, (period, return_val) in enumerate(zip(periods, returns)):
                ax1.annotate(f'{return_val:+.2f}%', 
                           (i, return_val), textcoords="offset points", 
                           xytext=(0,10), ha='center', fontsize=10, fontweight='bold')
            
            # 2. 胜率趋势线
            ax2.plot(periods, win_rates, marker='s', linewidth=3, markersize=8, 
                    color='green', label='Win Rate')
            ax2.fill_between(periods, win_rates, alpha=0.3, color='green')
            ax2.set_title('Win Rate Trend Over Time', fontweight='bold')
            ax2.set_ylabel('Win Rate (%)')
            ax2.set_ylim(0, 100)
            ax2.axhline(y=50, color='red', linestyle='--', alpha=0.7, label='50% Baseline')
            ax2.grid(True, alpha=0.3)
            ax2.legend()
            
            # 添加数值标签
            for i, (period, win_rate) in enumerate(zip(periods, win_rates)):
                ax2.annotate(f'{win_rate:.1f}%', 
                           (i, win_rate), textcoords="offset points", 
                           xytext=(0,10), ha='center', fontsize=10, fontweight='bold')
            
            # 3. 收益率vs胜率散点图
            scatter = ax3.scatter(win_rates, returns, s=200, c=range(len(periods)), 
                                cmap='viridis', alpha=0.8, edgecolors='black', linewidth=1)
            ax3.set_title('Returns vs Win Rate Relationship', fontweight='bold')
            ax3.set_xlabel('Win Rate (%)')
            ax3.set_ylabel('Average Returns (%)')
            ax3.axhline(y=0, color='red', linestyle='--', alpha=0.7)
            ax3.axvline(x=50, color='red', linestyle='--', alpha=0.7)
            ax3.grid(True, alpha=0.3)
            
            # 添加时间段标签
            for i, (period, win_rate, return_val) in enumerate(zip(periods, win_rates, returns)):
                ax3.annotate(period, (win_rate, return_val), 
                           xytext=(5, 5), textcoords='offset points',
                           fontsize=12, fontweight='bold', color='white',
                           bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.7))
            
            # 添加象限标注
            ax3.text(75, max(returns)*0.8, 'High Win Rate\nHigh Return', ha='center', va='center',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgreen', alpha=0.7))
            ax3.text(25, max(returns)*0.8, 'Low Win Rate\nHigh Return', ha='center', va='center',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor='lightyellow', alpha=0.7))
            
            plt.tight_layout()
            
            # 保存图表
            output_path = self.plots_dir / filename
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            logger.info(f"Saved time analysis chart: {output_path}")
            
            plt.show()
            plt.close()
            
        except Exception as e:
            logger.error(f"Error creating time analysis chart: {e}")
    
    def generate_full_report(self, performance_results: Dict[str, Dict], 
                           overall_stats: Dict, backtest_summary: Dict):
        """
        生成完整报告 (控制台 + 图表)
        
        Args:
            performance_results: 表现分析结果
            overall_stats: 整体统计数据  
            backtest_summary: 回测总结
        """
        # 打印控制台报告
        self.print_console_report(performance_results, overall_stats, backtest_summary)
        
        # 生成图表
        logger.info("Generating visualization charts...")
        
        try:
            self.create_performance_overview_chart(overall_stats)
            self.create_symbol_comparison_chart(performance_results)
            self.create_time_analysis_chart(overall_stats)
            
            print(f"\n📊 Visualization charts saved to {self.plots_dir} directory:")
            print("  - performance_overview.png (Performance Overview)")
            print("  - symbol_comparison.png (Symbol Performance Comparison)")
            print("  - time_analysis.png (Time Dimension Analysis)")
            
        except Exception as e:
            logger.error(f"Error generating charts: {e}")
            print(f"⚠️  Chart generation encountered issues: {e}")

async def main():
    """测试报告生成器"""
    import logging
    from historical_data_manager import HistoricalDataManager
    from signal_backtester import SignalBacktester
    from performance_analyzer import PerformanceAnalyzer
    
    logging.basicConfig(level=logging.INFO)
    
    # 测试参数
    test_symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
    timeframe = '15m'
    lookback_days = 30
    lookback_offset = -1
    
    # 初始化组件
    data_manager = HistoricalDataManager(timeframe)
    backtester = SignalBacktester()
    analyzer = PerformanceAnalyzer()
    reporter = ReportGenerator()
    
    await data_manager.initialize()
    
    try:
        # 执行完整流程
        print("正在执行完整回测流程...")
        
        # 获取数据
        data_dict = await data_manager.fetch_batch_data(
            test_symbols, lookback_days, lookback_offset
        )
        
        # 回测信号
        backtest_results = await backtester.backtest_batch(data_dict)
        backtest_summary = backtester.get_backtest_summary(backtest_results)
        
        # 分析表现
        performance_results = await analyzer.analyze_batch_performance(
            backtest_results, data_dict
        )
        overall_stats = analyzer.get_overall_statistics(performance_results)
        
        # 生成完整报告
        reporter.generate_full_report(
            performance_results, overall_stats, backtest_summary
        )
    
    finally:
        await data_manager.cleanup()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())