#!/usr/bin/env python3
"""
Signal Backtester for TET Framework
Implements historical signal calculation and validation
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism
from data_processor import CryptoDataProcessor

logger = logging.getLogger(__name__)

class SignalBacktester:
    """
    信号回测引擎 - 计算历史信号并验证开仓条件
    """
    
    def __init__(self):
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        
        # 开仓条件参数 (基于用户实盘经验)
        self.confidence_threshold = 82.0  # 置信度 >= 82%
        self.timing_threshold = 1.66      # timing > 1.66
        
        # 信号类型阈值 (复用实时监控逻辑)
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0
        
    def calculate_indicators(self, data: pd.DataFrame) -> Optional[Dict]:
        """
        计算技术指标
        
        Args:
            data: OHLCV数据
            
        Returns:
            包含所有指标的字典
        """
        try:
            if data.empty or len(data) < 50:
                return None
            
            # 处理数据
            processor = CryptoDataProcessor()
            processed_data = processor.process_market_data(data)
            
            # 提取价格数据
            prices = processed_data['close']
            high = processed_data['high']
            low = processed_data['low']
            
            # 计算核心指标
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            
            return {
                'timestamp': data.index,
                'prices': prices,
                'high': high,
                'low': low,
                'trend_score': trend_score,
                'emotion_index': emotion_index,
                'anchored_trend': anchored_trend,
                'timing_indicator': timing_indicator
            }
            
        except Exception as e:
            logger.error(f"Error calculating indicators: {e}")
            return None
    
    def analyze_signal(self, timing: float, trend: float, emotion: float, 
                      price: float, timestamp: datetime) -> Dict:
        """
        分析信号类型和置信度 (复用实时监控逻辑)
        
        Args:
            timing: 时机指标值
            trend: 趋势分数
            emotion: 情绪指数
            price: 当前价格
            timestamp: 时间戳
            
        Returns:
            信号分析结果
        """
        # 确定信号类型
        if timing > self.strong_buy_threshold:
            if timing > 1.5:
                signal_type = 'STRONG_BUY'
                urgency = 'HIGH'
            else:
                signal_type = 'BUY'
                urgency = 'MEDIUM'
        elif timing < self.strong_sell_threshold:
            if timing < -1.5:
                signal_type = 'STRONG_SELL'
                urgency = 'HIGH'
            else:
                signal_type = 'SELL'
                urgency = 'MEDIUM'
        else:
            signal_type = 'HOLD'
            urgency = 'LOW'
        
        # 计算置信度
        confidence = min(abs(timing) / 2.0, 1.0) * 100
        
        return {
            'signal_type': signal_type,
            'timing_value': timing,
            'trend_value': trend,
            'emotion_value': emotion,
            'confidence': confidence,
            'urgency': urgency,
            'price': price,
            'timestamp': timestamp,
            'meets_entry_criteria': self._meets_entry_criteria(confidence, timing)
        }
    
    def _meets_entry_criteria(self, confidence: float, timing: float) -> bool:
        """
        检查是否满足开仓条件
        
        Args:
            confidence: 置信度
            timing: 时机指标
            
        Returns:
            是否满足开仓条件
        """
        return (confidence >= self.confidence_threshold and 
                timing > self.timing_threshold)
    
    def find_historical_signals(self, indicators: Dict) -> List[Dict]:
        """
        查找历史信号点
        
        Args:
            indicators: 指标数据字典
            
        Returns:
            历史信号列表
        """
        signals = []
        
        timestamps = indicators['timestamp']
        prices = indicators['prices']
        timing_values = indicators['timing_indicator']
        trend_values = indicators['anchored_trend']
        emotion_values = indicators['emotion_index']
        
        # 遍历所有时间点寻找信号
        for i in range(len(timestamps)):
            # 跳过NaN值
            if (np.isnan(timing_values[i]) or 
                np.isnan(trend_values[i]) or 
                np.isnan(emotion_values[i])):
                continue
            
            # 分析当前时点的信号
            signal = self.analyze_signal(
                timing_values[i],
                trend_values[i], 
                emotion_values[i],
                prices[i],
                timestamps[i]
            )
            
            # 只记录满足开仓条件的信号
            if signal['meets_entry_criteria']:
                signals.append(signal)
        
        logger.info(f"Found {len(signals)} valid trading signals (no interval filtering)")
        return signals
    
    def calculate_signal_intervals(self, signals: List[Dict], 
                                 min_interval_hours: int = 4) -> List[Dict]:
        """
        过滤信号间隔，避免过于频繁的信号
        
        Args:
            signals: 原始信号列表
            min_interval_hours: 最小信号间隔(小时)
            
        Returns:
            过滤后的信号列表
        """
        if not signals:
            return []
        
        # 按时间排序
        signals.sort(key=lambda x: x['timestamp'])
        
        filtered_signals = [signals[0]]  # 保留第一个信号
        
        for signal in signals[1:]:
            last_signal_time = filtered_signals[-1]['timestamp']
            current_time = signal['timestamp']
            
            # 检查时间间隔
            time_diff = current_time - last_signal_time
            if time_diff.total_seconds() >= min_interval_hours * 3600:
                filtered_signals.append(signal)
        
        logger.info(f"Filtered signals: {len(filtered_signals)}/{len(signals)} "
                   f"(min interval: {min_interval_hours}h)")
        
        return filtered_signals
    
    async def backtest_symbol(self, symbol: str, data: pd.DataFrame, 
                            filter_intervals: bool = False) -> Dict:
        """
        回测单个交易对
        
        Args:
            symbol: 交易对符号
            data: 历史数据
            filter_intervals: 是否过滤信号间隔
            
        Returns:
            回测结果
        """
        try:
            logger.info(f"Backtesting {symbol}...")
            
            # 计算指标
            indicators = self.calculate_indicators(data)
            if not indicators:
                logger.warning(f"Failed to calculate indicators for {symbol}")
                return {
                    'symbol': symbol,
                    'signals': [],
                    'error': 'Failed to calculate indicators'
                }
            
            # 查找信号
            signals = self.find_historical_signals(indicators)
            
            # 不进行信号间隔过滤，保留所有满足条件的信号
            # if filter_intervals and signals:
            #     signals = self.calculate_signal_intervals(signals)
            
            return {
                'symbol': symbol,
                'signals': signals,
                'data_start': data.index[0],
                'data_end': data.index[-1],
                'data_points': len(data),
                'signal_count': len(signals)
            }
            
        except Exception as e:
            logger.error(f"Error backtesting {symbol}: {e}")
            return {
                'symbol': symbol,
                'signals': [],
                'error': str(e)
            }
    
    async def backtest_batch(self, data_dict: Dict[str, pd.DataFrame], 
                           filter_intervals: bool = False) -> Dict[str, Dict]:
        """
        批量回测多个交易对
        
        Args:
            data_dict: {symbol: DataFrame} 数据字典
            filter_intervals: 是否过滤信号间隔
            
        Returns:
            {symbol: backtest_result} 回测结果字典
        """
        results = {}
        
        # 处理有效数据的交易对
        valid_symbols = [symbol for symbol, data in data_dict.items() 
                        if data is not None and not data.empty]
        
        logger.info(f"Starting backtest for {len(valid_symbols)} symbols...")
        
        # 并发回测（限制并发数避免过载）
        semaphore = asyncio.Semaphore(5)  # 限制同时处理5个
        
        async def backtest_with_semaphore(symbol: str, data: pd.DataFrame):
            async with semaphore:
                return await self.backtest_symbol(symbol, data, filter_intervals)
        
        # 创建任务
        tasks = [
            backtest_with_semaphore(symbol, data_dict[symbol])
            for symbol in valid_symbols
        ]
        
        # 执行回测
        backtest_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理结果
        for symbol, result in zip(valid_symbols, backtest_results):
            if isinstance(result, Exception):
                logger.error(f"Backtest error for {symbol}: {result}")
                results[symbol] = {
                    'symbol': symbol,
                    'signals': [],
                    'error': str(result)
                }
            else:
                results[symbol] = result
        
        # 统计结果
        total_signals = sum(len(r.get('signals', [])) for r in results.values())
        successful_symbols = sum(1 for r in results.values() if not r.get('error'))
        
        logger.info(f"Backtest completed: {successful_symbols}/{len(valid_symbols)} "
                   f"symbols, {total_signals} total signals")
        
        return results
    
    def get_backtest_summary(self, results: Dict[str, Dict]) -> Dict:
        """
        生成回测总结
        
        Args:
            results: 回测结果字典
            
        Returns:
            回测总结统计
        """
        summary = {
            'total_symbols': len(results),
            'successful_symbols': 0,
            'failed_symbols': 0,
            'total_signals': 0,
            'signals_by_type': {'STRONG_BUY': 0, 'STRONG_SELL': 0},
            'symbols_with_signals': 0,
            'average_signals_per_symbol': 0,
            'date_range': {'start': None, 'end': None}
        }
        
        signals_by_symbol = []
        
        for symbol, result in results.items():
            if result.get('error'):
                summary['failed_symbols'] += 1
                continue
                
            summary['successful_symbols'] += 1
            signals = result.get('signals', [])
            signal_count = len(signals)
            summary['total_signals'] += signal_count
            
            if signal_count > 0:
                summary['symbols_with_signals'] += 1
                signals_by_symbol.append(signal_count)
                
                # 统计信号类型
                for signal in signals:
                    signal_type = signal.get('signal_type', '')
                    if signal_type in summary['signals_by_type']:
                        summary['signals_by_type'][signal_type] += 1
                
                # 更新日期范围
                if 'data_start' in result and 'data_end' in result:
                    if not summary['date_range']['start']:
                        summary['date_range']['start'] = result['data_start']
                        summary['date_range']['end'] = result['data_end']
                    else:
                        summary['date_range']['start'] = min(
                            summary['date_range']['start'], 
                            result['data_start']
                        )
                        summary['date_range']['end'] = max(
                            summary['date_range']['end'], 
                            result['data_end']
                        )
        
        # 计算平均值
        if summary['symbols_with_signals'] > 0:
            summary['average_signals_per_symbol'] = (
                summary['total_signals'] / summary['symbols_with_signals']
            )
        
        return summary

async def main():
    """测试信号回测器"""
    import logging
    from historical_data_manager import HistoricalDataManager
    
    logging.basicConfig(level=logging.INFO)
    
    # 测试参数
    test_symbols = ['BTC/USDT', 'ETH/USDT']
    timeframe = '15m'
    lookback_days = 30
    lookback_offset = -1
    
    # 初始化组件
    data_manager = HistoricalDataManager(timeframe)
    backtester = SignalBacktester()
    
    await data_manager.initialize()
    
    try:
        # 获取历史数据
        print("正在获取历史数据...")
        data_dict = await data_manager.fetch_batch_data(
            test_symbols, lookback_days, lookback_offset
        )
        
        # 执行回测
        print("正在执行信号回测...")
        results = await backtester.backtest_batch(data_dict)
        
        # 显示结果
        summary = backtester.get_backtest_summary(results)
        
        print(f"\n{'='*60}")
        print("信号回测结果总结")
        print(f"{'='*60}")
        print(f"处理币种: {summary['successful_symbols']}/{summary['total_symbols']}")
        print(f"发现信号: {summary['total_signals']} 个")
        print(f"强买信号: {summary['signals_by_type']['STRONG_BUY']} 个")
        print(f"强卖信号: {summary['signals_by_type']['STRONG_SELL']} 个")
        print(f"有信号币种: {summary['symbols_with_signals']}")
        print(f"平均信号数: {summary['average_signals_per_symbol']:.1f}")
        
        if summary['date_range']['start']:
            print(f"数据时间范围: {summary['date_range']['start'].strftime('%Y-%m-%d')} "
                  f"到 {summary['date_range']['end'].strftime('%Y-%m-%d')}")
        
        # 详细结果
        print(f"\n详细结果:")
        for symbol, result in results.items():
            signals = result.get('signals', [])
            print(f"{symbol:12} | 信号数: {len(signals):2} | "
                  f"时间范围: {result.get('data_start', 'N/A')} 到 "
                  f"{result.get('data_end', 'N/A')}")
    
    finally:
        await data_manager.cleanup()

if __name__ == "__main__":
    asyncio.run(main())