#!/usr/bin/env python3
"""
Performance Analyzer for Signal Backtesting
Analyzes signal performance across multiple time horizons
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import sys
import os

logger = logging.getLogger(__name__)

class PerformanceAnalyzer:
    """
    信号表现分析器 - 分析信号后的价格表现
    """
    
    def __init__(self):
        # 评估时间点 (分钟)
        self.evaluation_periods = [5, 15, 30, 60, 120]
        
    def calculate_returns_and_drawdown(self, signal_time: datetime, signal_price: float,
                                     price_data: pd.DataFrame) -> Dict:
        """
        计算信号后各时间点的收益率和最大回撤
        
        Args:
            signal_time: 信号时间
            signal_price: 信号时的价格
            price_data: 价格数据 (包含 high, low, close列)
            
        Returns:
            包含收益率和回撤数据的字典
        """
        results = {
            'returns': {},  # 各时间点收益率
            'max_returns': {},  # 各时间段最大收益率
            'max_drawdown': 0.0,  # 最大回撤
            'min_price': signal_price,  # 期间最低价
            'max_price': signal_price   # 期间最高价
        }
        
        try:
            # 找到信号时间点在数据中的位置
            signal_idx = None
            for i, timestamp in enumerate(price_data.index):
                if timestamp >= signal_time:
                    signal_idx = i
                    break
            
            if signal_idx is None:
                logger.warning(f"Signal time {signal_time} not found in price data")
                return results
            
            # 计算各评估时间点的收益率和最大收益率
            for period_minutes in self.evaluation_periods:
                target_time = signal_time + timedelta(minutes=period_minutes)
                
                # 找到最接近目标时间的数据点
                target_idx = signal_idx
                min_time_diff = float('inf')
                
                for i in range(signal_idx, len(price_data)):
                    time_diff = abs((price_data.index[i] - target_time).total_seconds())
                    if time_diff < min_time_diff:
                        min_time_diff = time_diff
                        target_idx = i
                    else:
                        break  # 时间差开始增大，停止搜索
                
                # 计算收益率
                if target_idx < len(price_data):
                    target_price = price_data['close'].iloc[target_idx]
                    return_pct = (target_price - signal_price) / signal_price * 100
                    results['returns'][f'{period_minutes}m'] = return_pct
                    
                    # 计算该时间段内的最大收益率
                    period_data = price_data.iloc[signal_idx:target_idx+1]
                    if not period_data.empty:
                        max_price_in_period = period_data['high'].max()
                        max_return_pct = (max_price_in_period - signal_price) / signal_price * 100
                        results['max_returns'][f'{period_minutes}m'] = max_return_pct
                    else:
                        results['max_returns'][f'{period_minutes}m'] = None
                else:
                    results['returns'][f'{period_minutes}m'] = None
                    results['max_returns'][f'{period_minutes}m'] = None
            
            # 计算期间最大回撤 (取信号后2小时内的数据)
            end_time = signal_time + timedelta(hours=2)
            period_data = price_data[
                (price_data.index >= signal_time) & 
                (price_data.index <= end_time)
            ]
            
            if not period_data.empty:
                # 记录期间高低点
                results['min_price'] = float(period_data['low'].min())
                results['max_price'] = float(period_data['high'].max())
                
                # 计算最大回撤 (相对于信号价格)
                min_price = results['min_price']
                max_drawdown_pct = (min_price - signal_price) / signal_price * 100
                results['max_drawdown'] = max_drawdown_pct
            
        except Exception as e:
            logger.error(f"Error calculating returns: {e}")
        
        return results
    
    def calculate_stability_score(self, signals: List[Dict], 
                                timeframes: List[str] = ['15m', '30m', '1h']) -> float:
        """
        计算稳定度评分 - 基于多时间框架信号一致性
        
        Args:
            signals: 信号列表
            timeframes: 要评估的时间框架
            
        Returns:
            稳定度评分 (0-10分)
        """
        if not signals:
            return 0.0
        
        try:
            # 统计各类型信号数量
            signal_types = [s.get('signal_type', 'HOLD') for s in signals]
            buy_signals = signal_types.count('STRONG_BUY') + signal_types.count('BUY')
            sell_signals = signal_types.count('STRONG_SELL') + signal_types.count('SELL')
            hold_signals = signal_types.count('HOLD')
            total_signals = len(signals)
            
            if total_signals == 0:
                return 0.0
            
            # 基础一致性评分 - 主导信号类型占比
            buy_ratio = buy_signals / total_signals
            sell_ratio = sell_signals / total_signals
            hold_ratio = hold_signals / total_signals
            
            # 找到主导信号类型
            dominant_ratio = max(buy_ratio, sell_ratio, hold_ratio)
            
            # 一致性分数 (0-5分)
            consistency_score = dominant_ratio * 5
            
            # 信号强度评分 (0-3分) - 基于timing指标的强度
            timing_values = [s.get('timing_value', 0) for s in signals if s.get('timing_value') is not None]
            if timing_values:
                avg_abs_timing = np.mean([abs(t) for t in timing_values])
                strength_score = min(avg_abs_timing / 2.0, 1.0) * 3
            else:
                strength_score = 0
            
            # 信号频率评分 (0-2分) - 适度的信号频率
            if total_signals >= 3 and total_signals <= 10:
                frequency_score = 2.0
            elif total_signals >= 1:
                frequency_score = 1.0
            else:
                frequency_score = 0.0
            
            # 总评分
            stability_score = consistency_score + strength_score + frequency_score
            
            return min(stability_score, 10.0)  # 最高10分
            
        except Exception as e:
            logger.error(f"Error calculating stability score: {e}")
            return 0.0
    
    async def analyze_signal_performance(self, symbol: str, signals: List[Dict], 
                                       price_data: pd.DataFrame) -> Dict:
        """
        分析单个币种的信号表现
        
        Args:
            symbol: 交易对符号
            signals: 信号列表
            price_data: 价格数据
            
        Returns:
            信号表现分析结果
        """
        if not signals:
            return {
                'symbol': symbol,
                'signal_count': 0,
                'performance': {},
                'stability_score': 0.0,
                'error': 'No signals to analyze'
            }
        
        try:
            logger.info(f"Analyzing performance for {symbol}: {len(signals)} signals")
            
            # 分析每个信号的表现
            signal_performances = []
            
            for signal in signals:
                signal_time = signal.get('timestamp')
                signal_price = signal.get('price')
                
                if not signal_time or not signal_price:
                    continue
                
                # 计算该信号的表现
                performance = self.calculate_returns_and_drawdown(
                    signal_time, signal_price, price_data
                )
                
                performance['signal_type'] = signal.get('signal_type')
                performance['timing_value'] = signal.get('timing_value')
                performance['confidence'] = signal.get('confidence')
                
                signal_performances.append(performance)
            
            if not signal_performances:
                return {
                    'symbol': symbol,
                    'signal_count': 0,
                    'performance': {},
                    'stability_score': 0.0,
                    'error': 'No valid signal performances'
                }
            
            # 聚合统计
            aggregated_performance = self._aggregate_performance(signal_performances)
            
            # 计算稳定度评分
            stability_score = self.calculate_stability_score(signals)
            
            return {
                'symbol': symbol,
                'signal_count': len(signal_performances),
                'performance': aggregated_performance,
                'stability_score': stability_score,
                'individual_performances': signal_performances
            }
            
        except Exception as e:
            logger.error(f"Error analyzing performance for {symbol}: {e}")
            return {
                'symbol': symbol,
                'signal_count': 0,
                'performance': {},
                'stability_score': 0.0,
                'error': str(e)
            }
    
    def _aggregate_performance(self, performances: List[Dict]) -> Dict:
        """
        聚合多个信号的表现数据
        
        Args:
            performances: 单个信号表现列表
            
        Returns:
            聚合表现数据
        """
        if not performances:
            return {}
        
        aggregated = {
            'avg_returns': {},
            'avg_max_returns': {},  # 各时间段平均最大收益
            'win_rates': {},
            'avg_max_drawdown': 0.0,
            'best_return': {},
            'worst_return': {},
            'total_signals_analyzed': len(performances)
        }
        
        # 聚合各时间周期的收益率和最大收益率
        for period_minutes in self.evaluation_periods:
            period_key = f'{period_minutes}m'
            period_returns = []
            period_max_returns = []
            
            for perf in performances:
                returns = perf.get('returns', {})
                max_returns = perf.get('max_returns', {})
                
                if period_key in returns and returns[period_key] is not None:
                    period_returns.append(returns[period_key])
                
                if period_key in max_returns and max_returns[period_key] is not None:
                    period_max_returns.append(max_returns[period_key])
            
            if period_returns:
                # 平均收益率
                aggregated['avg_returns'][period_key] = np.mean(period_returns)
                
                # 胜率 (正收益率的比例)
                positive_returns = sum(1 for r in period_returns if r > 0)
                aggregated['win_rates'][period_key] = positive_returns / len(period_returns) * 100
                
                # 最佳和最差收益率
                aggregated['best_return'][period_key] = max(period_returns)
                aggregated['worst_return'][period_key] = min(period_returns)
            
            if period_max_returns:
                # 平均最大收益率
                aggregated['avg_max_returns'][period_key] = np.mean(period_max_returns)
        
        # 平均最大回撤
        max_drawdowns = [p.get('max_drawdown', 0) for p in performances 
                        if p.get('max_drawdown') is not None]
        if max_drawdowns:
            aggregated['avg_max_drawdown'] = np.mean(max_drawdowns)
        
        # 移除单一最大收益计算，改为各时间段最大收益
        
        return aggregated
    
    async def analyze_batch_performance(self, backtest_results: Dict[str, Dict], 
                                      data_dict: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
        """
        批量分析多个币种的信号表现
        
        Args:
            backtest_results: 回测结果字典
            data_dict: 价格数据字典
            
        Returns:
            {symbol: performance_analysis} 表现分析结果字典
        """
        results = {}
        
        # 筛选有效的回测结果
        valid_symbols = []
        for symbol, backtest_result in backtest_results.items():
            if (not backtest_result.get('error') and 
                backtest_result.get('signals') and 
                symbol in data_dict and 
                data_dict[symbol] is not None):
                valid_symbols.append(symbol)
        
        logger.info(f"Analyzing performance for {len(valid_symbols)} symbols...")
        
        # 并发分析表现
        semaphore = asyncio.Semaphore(10)  # 限制并发数
        
        async def analyze_with_semaphore(symbol: str):
            async with semaphore:
                signals = backtest_results[symbol]['signals']
                price_data = data_dict[symbol]
                return await self.analyze_signal_performance(symbol, signals, price_data)
        
        # 创建任务
        tasks = [analyze_with_semaphore(symbol) for symbol in valid_symbols]
        
        # 执行分析
        analysis_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        for symbol, result in zip(valid_symbols, analysis_results):
            if isinstance(result, Exception):
                logger.error(f"Performance analysis error for {symbol}: {result}")
                results[symbol] = {
                    'symbol': symbol,
                    'signal_count': 0,
                    'performance': {},
                    'stability_score': 0.0,
                    'error': str(result)
                }
            else:
                results[symbol] = result
        
        logger.info(f"Performance analysis completed for {len(results)} symbols")
        return results
    
    def get_overall_statistics(self, performance_results: Dict[str, Dict]) -> Dict:
        """
        计算整体统计数据
        
        Args:
            performance_results: 表现分析结果字典
            
        Returns:
            整体统计数据
        """
        stats = {
            'total_symbols': len(performance_results),
            'symbols_with_signals': 0,
            'total_signals_analyzed': 0,
            'avg_stability_score': 0.0,
            'overall_win_rates': {},
            'overall_avg_returns': {},
            'top_performers': [],
            'stability_distribution': {'high': 0, 'medium': 0, 'low': 0}
        }
        
        valid_results = []
        stability_scores = []
        
        for symbol, result in performance_results.items():
            if result.get('error') or result.get('signal_count', 0) == 0:
                continue
                
            valid_results.append(result)
            stats['symbols_with_signals'] += 1
            stats['total_signals_analyzed'] += result.get('signal_count', 0)
            
            # 稳定度分数
            stability_score = result.get('stability_score', 0)
            stability_scores.append(stability_score)
            
            if stability_score >= 7:
                stats['stability_distribution']['high'] += 1
            elif stability_score >= 4:
                stats['stability_distribution']['medium'] += 1
            else:
                stats['stability_distribution']['low'] += 1
        
        # 计算平均稳定度分数
        if stability_scores:
            stats['avg_stability_score'] = np.mean(stability_scores)
        
        # 聚合收益率和胜率统计
        if valid_results:
            for period_minutes in self.evaluation_periods:
                period_key = f'{period_minutes}m'
                
                # 收集该时间段的数据
                period_avg_returns = []
                period_win_rates = []
                
                for result in valid_results:
                    performance = result.get('performance', {})
                    if period_key in performance.get('avg_returns', {}):
                        period_avg_returns.append(performance['avg_returns'][period_key])
                    if period_key in performance.get('win_rates', {}):
                        period_win_rates.append(performance['win_rates'][period_key])
                
                # 计算整体统计
                if period_avg_returns:
                    stats['overall_avg_returns'][period_key] = np.mean(period_avg_returns)
                if period_win_rates:
                    stats['overall_win_rates'][period_key] = np.mean(period_win_rates)
        
        # 找出表现最佳的币种 (基于稳定度评分)
        sorted_results = sorted(valid_results, 
                              key=lambda x: x.get('stability_score', 0), 
                              reverse=True)
        stats['top_performers'] = sorted_results[:10]  # 前10名
        
        return stats

async def main():
    """测试表现分析器"""
    import logging
    from historical_data_manager import HistoricalDataManager
    from signal_backtester import SignalBacktester
    
    logging.basicConfig(level=logging.INFO)
    
    # 测试参数
    test_symbols = ['BTC/USDT', 'ETH/USDT']
    timeframe = '15m'
    lookback_days = 30
    lookback_offset = -1
    
    # 初始化组件
    data_manager = HistoricalDataManager(timeframe)
    backtester = SignalBacktester()
    analyzer = PerformanceAnalyzer()
    
    await data_manager.initialize()
    
    try:
        # 获取数据并回测
        print("正在获取历史数据和执行回测...")
        data_dict = await data_manager.fetch_batch_data(
            test_symbols, lookback_days, lookback_offset
        )
        
        backtest_results = await backtester.backtest_batch(data_dict)
        
        # 分析表现
        print("正在分析信号表现...")
        performance_results = await analyzer.analyze_batch_performance(
            backtest_results, data_dict
        )
        
        # 整体统计
        overall_stats = analyzer.get_overall_statistics(performance_results)
        
        # 显示结果
        print(f"\n{'='*60}")
        print("信号表现分析结果")
        print(f"{'='*60}")
        print(f"分析币种: {overall_stats['symbols_with_signals']}/{overall_stats['total_symbols']}")
        print(f"总信号数: {overall_stats['total_signals_analyzed']}")
        print(f"平均稳定度: {overall_stats['avg_stability_score']:.2f}/10")
        
        print(f"\n稳定度分布:")
        print(f"  高 (7-10分): {overall_stats['stability_distribution']['high']} 个")
        print(f"  中 (4-7分): {overall_stats['stability_distribution']['medium']} 个") 
        print(f"  低 (0-4分): {overall_stats['stability_distribution']['low']} 个")
        
        if overall_stats['overall_win_rates']:
            print(f"\n整体胜率:")
            for period, win_rate in overall_stats['overall_win_rates'].items():
                print(f"  {period}: {win_rate:.1f}%")
        
        if overall_stats['overall_avg_returns']:
            print(f"\n平均收益率:")
            for period, return_rate in overall_stats['overall_avg_returns'].items():
                print(f"  {period}: {return_rate:+.2f}%")
        
        # 详细结果
        print(f"\n详细币种表现:")
        for symbol, result in performance_results.items():
            if not result.get('error'):
                print(f"{symbol:12} | 信号: {result['signal_count']:2} | "
                      f"稳定度: {result['stability_score']:.1f}/10")
    
    finally:
        await data_manager.cleanup()

if __name__ == "__main__":
    asyncio.run(main())