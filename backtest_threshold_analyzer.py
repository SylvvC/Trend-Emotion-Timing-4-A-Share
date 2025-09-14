"""
Backtest-based Threshold Analyzer for TET Framework
基于历史回测的阈值分析器 - 使用历史数据回测不同阈值的效果
多时间框架风险收益分析版本
"""

import asyncio
import json
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sys
import os

# 添加src路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism
import numpy as np

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 自定义JSON编码器
class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

class BacktestThresholdAnalyzer:
    """基于历史回测的阈值分析器 - 多时间框架风险收益分析"""
    
    def __init__(self):
        self.data_processor = CryptoDataProcessor()
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        
        # 回测参数
        self.backtest_days = 30
        # 多时间框架分析（分钟）
        self.analysis_timeframes = [15, 30, 60, 120, 240]
        self.min_signals_required = 5  # 降低最小信号要求，避免过度筛选
        
        # 改进的阈值搜索范围 - 更细致的网格搜索
        self.timing_thresholds = np.arange(1.5, 1.75, 0.025)  # 更细的步长
        self.confidence_thresholds = np.arange(70, 90, 2.5)   # 更细的步长，避免过高阈值
        
        # 从配置文件导入交易对
        try:
            from config import DEFAULT_SYMBOLS
            self.symbols = DEFAULT_SYMBOLS
        except ImportError:
            self.symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT"]
    
    async def __aenter__(self):
        await self.data_processor.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.data_processor.cleanup()
    
    def _get_threshold_rec_key(self, symbol: str) -> str:
        return f"tet:threshold_rec:{symbol.replace('/', '_')}"
    
    async def get_historical_data_for_backtest(self, symbol: str) -> Optional[pd.DataFrame]:
        """获取用于回测的历史数据"""
        try:
            # 获取更长的历史数据用于回测
            data = await self.data_processor.fetch_historical_data(
                symbol, days=self.backtest_days + 7, timeframe='15m'  # 多取7天确保数据充足
            )
            
            if data.empty or len(data) < 200:  # 提高最小数据要求
                logger.warning(f"{symbol}: 历史数据不足，无法进行回测")
                return None
            
            return data
            
        except Exception as e:
            logger.error(f"{symbol}: 获取回测数据失败: {e}")
            return None
    
    def calculate_historical_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """计算历史数据的所有信号"""
        try:
            # 处理市场数据
            processed_data = self.data_processor.process_market_data(data)
            
            # 计算技术指标 - 使用与实时系统相同的逻辑
            prices = processed_data['close']
            high = processed_data['high']
            low = processed_data['low']
            
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            
            # 计算置信度 - 使用与实时系统相同的公式
            confidence = np.array([min(abs(t) / 2.0, 1.0) * 100 for t in timing_indicator])
            
            # 创建信号DataFrame
            signals_df = pd.DataFrame({
                'timestamp': data.index,
                'open': data['open'],
                'high': data['high'],
                'low': data['low'],
                'close': data['close'],
                'volume': data['volume'],
                'timing_indicator': timing_indicator,
                'anchored_trend': anchored_trend,
                'emotion_index': emotion_index,
                'confidence': confidence
            })
            
            # 过滤掉NaN值
            signals_df = signals_df.dropna()
            
            return signals_df
            
        except Exception as e:
            logger.error(f"计算历史信号失败: {e}")
            return pd.DataFrame()
    
    def analyze_signal_risk_reward(self, signals_df: pd.DataFrame, 
                                 timing_threshold: float, confidence_threshold: float) -> Dict:
        """分析特定阈值下的信号风险收益表现"""
        try:
            if signals_df.empty:
                return self._get_empty_analysis_result()
            
            # 筛选符合阈值的信号
            strong_buy_signals = signals_df[
                (signals_df['timing_indicator'] >= timing_threshold) &
                (signals_df['confidence'] >= confidence_threshold)
            ].copy()
            
            strong_sell_signals = signals_df[
                (signals_df['timing_indicator'] <= -timing_threshold) &
                (signals_df['confidence'] >= confidence_threshold)
            ].copy()
            
            # 分析买入和卖出信号
            buy_analysis = self._analyze_signals_multi_timeframe(strong_buy_signals, signals_df, 'buy')
            sell_analysis = self._analyze_signals_multi_timeframe(strong_sell_signals, signals_df, 'sell')
            
            # 合并结果
            return self._merge_signal_analysis(buy_analysis, sell_analysis)
            
        except Exception as e:
            logger.error(f"分析信号风险收益失败: {e}")
            return self._get_empty_analysis_result()
    
    def _analyze_signals_multi_timeframe(self, target_signals: pd.DataFrame, 
                                       all_data: pd.DataFrame, signal_type: str) -> Dict:
        """多时间框架分析信号表现"""
        if target_signals.empty:
            return {f'{signal_type}_signals': 0, f'{signal_type}_timeframe_analysis': {}}
        
        timeframe_results = {}
        
        for timeframe_minutes in self.analysis_timeframes:
            timeframe_name = self._get_timeframe_name(timeframe_minutes)
            results = []
            
            for idx, signal in target_signals.iterrows():
                result = self._analyze_single_signal(
                    signal, all_data, timeframe_minutes, signal_type
                )
                if result is not None:
                    results.append(result)
            
            if results:
                timeframe_results[timeframe_name] = self._calculate_timeframe_metrics(results)
            else:
                timeframe_results[timeframe_name] = self._get_empty_timeframe_metrics()
        
        return {
            f'{signal_type}_signals': len(target_signals),
            f'{signal_type}_timeframe_analysis': timeframe_results
        }
    
    def _analyze_single_signal(self, signal: pd.Series, all_data: pd.DataFrame, 
                             timeframe_minutes: int, signal_type: str) -> Optional[Dict]:
        """分析单个信号在特定时间框架下的表现"""
        try:
            entry_time = signal['timestamp']
            entry_price = signal['close']
            
            # 计算结束时间
            exit_time = entry_time + timedelta(minutes=timeframe_minutes)
            future_data = all_data[
                (all_data['timestamp'] > entry_time) & 
                (all_data['timestamp'] <= exit_time)
            ]
            
            if len(future_data) == 0:
                return None
            
            # 计算价格变化
            prices = future_data['close'].values
            highs = future_data['high'].values
            lows = future_data['low'].values
            
            if signal_type == 'buy':
                # 买入信号：计算最大收益和最大回撤
                max_profit = (np.max(highs) - entry_price) / entry_price
                max_drawdown = (entry_price - np.min(lows)) / entry_price
                final_return = (prices[-1] - entry_price) / entry_price
            else:  # sell信号
                # 卖出信号：做空逻辑，价格下跌为收益
                max_profit = (entry_price - np.min(lows)) / entry_price
                max_drawdown = (np.max(highs) - entry_price) / entry_price
                final_return = (entry_price - prices[-1]) / entry_price
            
            return {
                'max_profit': max_profit,
                'max_drawdown': max_drawdown,
                'final_return': final_return,
                'entry_price': entry_price,
                'timeframe_minutes': timeframe_minutes
            }
            
        except Exception as e:
            logger.debug(f"分析单个信号失败: {e}")
            return None
    
    def _calculate_timeframe_metrics(self, results: List[Dict]) -> Dict:
        """计算时间框架指标"""
        if not results:
            return self._get_empty_timeframe_metrics()
        
        max_profits = [r['max_profit'] for r in results]
        max_drawdowns = [r['max_drawdown'] for r in results]
        final_returns = [r['final_return'] for r in results]
        
        # 计算成功率（最终收益为正）
        success_count = len([r for r in final_returns if r > 0])
        success_rate = success_count / len(results)
        
        # 计算风险收益指标
        avg_max_profit = np.mean(max_profits)
        avg_max_drawdown = np.mean(max_drawdowns)
        avg_final_return = np.mean(final_returns)
        
        # 计算风险调整收益（夏普比率简化版）
        profit_to_risk_ratio = avg_max_profit / max(avg_max_drawdown, 0.001)
        
        # 计算稳定性指标
        profit_volatility = np.std(max_profits)
        drawdown_volatility = np.std(max_drawdowns)
        
        return {
            'signal_count': len(results),
            'success_rate': round(success_rate, 3),
            'avg_max_profit': round(avg_max_profit, 4),
            'avg_max_drawdown': round(avg_max_drawdown, 4),
            'avg_final_return': round(avg_final_return, 4),
            'profit_to_risk_ratio': round(profit_to_risk_ratio, 3),
            'profit_volatility': round(profit_volatility, 4),
            'drawdown_volatility': round(drawdown_volatility, 4),
            'max_single_profit': round(max(max_profits), 4),
            'max_single_drawdown': round(max(max_drawdowns), 4)
        }
    
    def _get_empty_timeframe_metrics(self) -> Dict:
        """空的时间框架指标"""
        return {
            'signal_count': 0,
            'success_rate': 0,
            'avg_max_profit': 0,
            'avg_max_drawdown': 0,
            'avg_final_return': 0,
            'profit_to_risk_ratio': 0,
            'profit_volatility': 0,
            'drawdown_volatility': 0,
            'max_single_profit': 0,
            'max_single_drawdown': 0
        }
    
    def _merge_signal_analysis(self, buy_analysis: Dict, sell_analysis: Dict) -> Dict:
        """合并买入和卖出信号分析结果"""
        result = {
            'total_signals': buy_analysis.get('buy_signals', 0) + sell_analysis.get('sell_signals', 0),
            'buy_signals': buy_analysis.get('buy_signals', 0),
            'sell_signals': sell_analysis.get('sell_signals', 0),
            'timeframe_analysis': {}
        }
        
        # 合并时间框架分析
        for timeframe_minutes in self.analysis_timeframes:
            timeframe_name = self._get_timeframe_name(timeframe_minutes)
            
            buy_tf = buy_analysis.get('buy_timeframe_analysis', {}).get(timeframe_name, {})
            sell_tf = sell_analysis.get('sell_timeframe_analysis', {}).get(timeframe_name, {})
            
            # 计算总体指标
            total_signals = buy_tf.get('signal_count', 0) + sell_tf.get('signal_count', 0)
            
            if total_signals > 0:
                # 加权平均计算综合指标
                buy_weight = buy_tf.get('signal_count', 0) / total_signals
                sell_weight = sell_tf.get('signal_count', 0) / total_signals
                
                combined_metrics = {
                    'total_signal_count': total_signals,
                    'buy_signal_count': buy_tf.get('signal_count', 0),
                    'sell_signal_count': sell_tf.get('signal_count', 0),
                    'combined_success_rate': round(
                        buy_tf.get('success_rate', 0) * buy_weight + 
                        sell_tf.get('success_rate', 0) * sell_weight, 3
                    ),
                    'combined_avg_max_profit': round(
                        buy_tf.get('avg_max_profit', 0) * buy_weight + 
                        sell_tf.get('avg_max_profit', 0) * sell_weight, 4
                    ),
                    'combined_avg_max_drawdown': round(
                        buy_tf.get('avg_max_drawdown', 0) * buy_weight + 
                        sell_tf.get('avg_max_drawdown', 0) * sell_weight, 4
                    ),
                    'combined_profit_to_risk_ratio': round(
                        buy_tf.get('profit_to_risk_ratio', 0) * buy_weight + 
                        sell_tf.get('profit_to_risk_ratio', 0) * sell_weight, 3
                    ),
                    'buy_metrics': buy_tf,
                    'sell_metrics': sell_tf
                }
            else:
                combined_metrics = {
                    'total_signal_count': 0,
                    'buy_signal_count': 0,
                    'sell_signal_count': 0,
                    'combined_success_rate': 0,
                    'combined_avg_max_profit': 0,
                    'combined_avg_max_drawdown': 0,
                    'combined_profit_to_risk_ratio': 0,
                    'buy_metrics': {},
                    'sell_metrics': {}
                }
            
            result['timeframe_analysis'][timeframe_name] = combined_metrics
        
        return result
    
    def _get_empty_analysis_result(self) -> Dict:
        """空的分析结果"""
        empty_tf_analysis = {}
        for timeframe_minutes in self.analysis_timeframes:
            timeframe_name = self._get_timeframe_name(timeframe_minutes)
            empty_tf_analysis[timeframe_name] = {
                'total_signal_count': 0,
                'combined_success_rate': 0,
                'combined_avg_max_profit': 0,
                'combined_avg_max_drawdown': 0,
                'combined_profit_to_risk_ratio': 0
            }
        
        return {
            'total_signals': 0,
            'timeframe_analysis': empty_tf_analysis
        }
    
    def _get_timeframe_name(self, minutes: int) -> str:
        """获取时间框架名称"""
        if minutes < 60:
            return f"{minutes}m"
        else:
            hours = minutes // 60
            return f"{hours}h"
    
    def _calculate_stability_score(self, analysis_result: Dict, timing_threshold: float, confidence_threshold: float) -> float:
        """
        改进的稳定性评分计算 - 平衡信号质量和频率
        重点考虑快速反应能力而不是极端阈值
        """
        try:
            timeframe_analysis = analysis_result.get('timeframe_analysis', {})
            total_signals = analysis_result.get('total_signals', 0)
            
            if not timeframe_analysis or total_signals == 0:
                return 0.0
            
            # 1. 信号频率评分 - 避免过度稀少的信号
            signal_frequency_score = min(total_signals / 20.0, 1.0)  # 20个信号为满分
            if total_signals < 8:  # 信号太少的严重惩罚
                signal_frequency_score *= 0.5
            
            # 2. 短期反应能力评分 - 重点关注15m和30m的表现
            short_term_scores = []
            for tf_name in ['15m', '30m']:  # 重点关注短期反应
                tf_data = timeframe_analysis.get(tf_name, {})
                if tf_data.get('total_signal_count', 0) > 0:
                    success_rate = tf_data.get('combined_success_rate', 0)
                    avg_drawdown = tf_data.get('combined_avg_max_drawdown', 0)
                    
                    # 快速反应评分：高成功率 + 低回撤
                    quick_response_score = success_rate * max(0, 1.0 - avg_drawdown * 8)  # 回撤超12.5%严重扣分
                    short_term_scores.append(quick_response_score)
            
            avg_short_term_score = np.mean(short_term_scores) if short_term_scores else 0
            
            # 3. 整体风险收益平衡评分
            all_success_rates = []
            all_profit_ratios = []
            all_drawdowns = []
            
            for tf_data in timeframe_analysis.values():
                if tf_data.get('total_signal_count', 0) > 0:
                    all_success_rates.append(tf_data.get('combined_success_rate', 0))
                    all_profit_ratios.append(tf_data.get('combined_profit_to_risk_ratio', 0))
                    all_drawdowns.append(tf_data.get('combined_avg_max_drawdown', 0))
            
            if not all_success_rates:
                return 0.0
            
            avg_success_rate = np.mean(all_success_rates)
            avg_profit_ratio = np.mean(all_profit_ratios)
            avg_drawdown = np.mean(all_drawdowns)
            
            # 风险收益平衡评分
            risk_reward_score = (
                avg_success_rate * 0.5 +  # 成功率50%权重
                min(avg_profit_ratio / 2.5, 1.0) * 0.3 +  # 收益风险比30%权重  
                max(0, 1.0 - avg_drawdown * 6) * 0.2  # 低回撤20%权重
            )
            
            # 4. 阈值适中性奖励 - 避免过于极端的阈值
            timing_penalty = 0
            if timing_threshold > 1.7:  # 时机阈值太高的惩罚
                timing_penalty = (timing_threshold - 1.7) * 0.5
            elif timing_threshold < 1.5:  # 时机阈值太低的惩罚  
                timing_penalty = (1.5 - timing_threshold) * 0.3
                
            confidence_penalty = 0
            if confidence_threshold > 85:  # 信心度太高的惩罚
                confidence_penalty = (confidence_threshold - 85) * 0.01
            elif confidence_threshold < 70:  # 信心度太低的惩罚
                confidence_penalty = (70 - confidence_threshold) * 0.005
            
            threshold_moderation_score = max(0, 1.0 - timing_penalty - confidence_penalty)
            
            # 5. 综合评分计算
            final_score = (
                signal_frequency_score * 0.25 +      # 信号频率25%
                avg_short_term_score * 0.35 +        # 短期反应35% (最重要)
                risk_reward_score * 0.25 +           # 风险收益25%
                threshold_moderation_score * 0.15    # 阈值适中性15%
            )
            
            return round(final_score, 4)
            
        except Exception as e:
            logger.error(f"计算稳定性评分失败: {e}")
            return 0.0
    
    async def find_optimal_thresholds(self, symbol: str) -> Optional[Dict]:
        """
        改进的最优阈值搜索 - 更注重实用性和平衡性
        """
        logger.info(f"开始多时间框架回测分析 {symbol}...")
        
        try:
            # 获取历史数据
            historical_data = await self.get_historical_data_for_backtest(symbol)
            if historical_data is None:
                return None
            
            # 计算所有历史信号
            signals_df = self.calculate_historical_signals(historical_data)
            if signals_df.empty:
                logger.warning(f"{symbol}: 无法计算历史信号")
                return None
            
            logger.info(f"{symbol}: 历史数据 {len(historical_data)} 条，信号数据 {len(signals_df)} 条")
            
            # 搜索最佳阈值组合 - 改进的评估逻辑
            candidates = []  # 存储候选方案
            
            for timing_thresh in self.timing_thresholds:
                for conf_thresh in self.confidence_thresholds:
                    analysis = self.analyze_signal_risk_reward(
                        signals_df, timing_thresh, conf_thresh
                    )
                    
                    # 基础信号数量筛选
                    if analysis['total_signals'] < self.min_signals_required:
                        continue
                    
                    # 计算改进的稳定性评分
                    stability_score = self._calculate_stability_score(
                        analysis, timing_thresh, conf_thresh
                    )
                    
                    # 添加候选方案
                    candidates.append({
                        'timing_threshold': timing_thresh,
                        'confidence_threshold': conf_thresh,
                        'stability_score': stability_score,
                        'analysis': analysis,
                        'total_signals': analysis['total_signals']
                    })
            
            if not candidates:
                logger.warning(f"{symbol}: 回测样本不足，无法给出推荐")
                return None
            
            # 多重筛选策略找最优方案
            # 1. 先筛选出稳定性评分前30%的候选方案
            candidates.sort(key=lambda x: x['stability_score'], reverse=True)
            top_candidates = candidates[:max(1, len(candidates) // 3)]
            
            # 2. 在前30%中，优先选择信号数量适中且短期表现好的方案
            best_candidate = None
            best_combined_score = 0
            
            for candidate in top_candidates:
                analysis = candidate['analysis']
                
                # 计算短期表现评分
                short_term_performance = 0
                for tf_name in ['15m', '30m']:
                    tf_data = analysis['timeframe_analysis'].get(tf_name, {})
                    if tf_data.get('total_signal_count', 0) > 0:
                        success_rate = tf_data.get('combined_success_rate', 0)
                        drawdown = tf_data.get('combined_avg_max_drawdown', 0)
                        performance = success_rate * max(0, 1.0 - drawdown * 5)
                        short_term_performance += performance
                
                short_term_performance /= 2  # 平均值
                
                # 信号频率评分
                signal_freq_score = min(candidate['total_signals'] / 15.0, 1.0)
                
                # 综合评分
                combined_score = (
                    candidate['stability_score'] * 0.5 +
                    short_term_performance * 0.3 +
                    signal_freq_score * 0.2
                )
                
                if combined_score > best_combined_score:
                    best_combined_score = combined_score
                    best_candidate = candidate
            
            if not best_candidate:
                best_candidate = candidates[0]  # 备用方案
            
            # 构建推荐结果
            recommendation = {
                'symbol': symbol,
                'optimal_timing_threshold': round(best_candidate['timing_threshold'], 2),
                'optimal_confidence_threshold': round(best_candidate['confidence_threshold'], 1),
                'stability_score': best_candidate['stability_score'],
                'combined_score': round(best_combined_score, 4),  # 新增综合评分
                'total_signals': best_candidate['analysis']['total_signals'],
                'buy_signals': best_candidate['analysis']['buy_signals'],
                'sell_signals': best_candidate['analysis']['sell_signals'],
                'timeframe_performance': best_candidate['analysis']['timeframe_analysis'],
                'backtest_days': self.backtest_days,
                'last_updated': datetime.now().isoformat(),
                # 添加关键短期指标用于验证
                'short_term_metrics': {
                    '15m_success_rate': best_candidate['analysis']['timeframe_analysis'].get('15m', {}).get('combined_success_rate', 0),
                    '15m_avg_drawdown': best_candidate['analysis']['timeframe_analysis'].get('15m', {}).get('combined_avg_max_drawdown', 0),
                    '30m_success_rate': best_candidate['analysis']['timeframe_analysis'].get('30m', {}).get('combined_success_rate', 0),
                    '30m_avg_drawdown': best_candidate['analysis']['timeframe_analysis'].get('30m', {}).get('combined_avg_max_drawdown', 0)
                }
            }
            
            logger.info(f"{symbol}: 最佳阈值 T≥{best_candidate['timing_threshold']:.1f} C≥{best_candidate['confidence_threshold']:.0f}% "
                    f"稳定性评分:{best_candidate['stability_score']:.4f} 综合评分:{best_combined_score:.4f} 样本:{best_candidate['analysis']['total_signals']}")
            
            return recommendation
            
        except Exception as e:
            logger.error(f"{symbol}: 回测分析失败: {e}")
            return None
    
    async def analyze_all_symbols(self) -> Dict[str, Dict]:
        """回测分析所有币种"""
        logger.info(f"开始批量多时间框架回测分析 {len(self.symbols)} 个币种...")
        
        recommendations = {}
        successful_count = 0
        
        for symbol in self.symbols:
            try:
                recommendation = await self.find_optimal_thresholds(symbol)
                if recommendation:
                    recommendations[symbol] = recommendation
                    
                    # 存储到Redis
                    await self._store_recommendation(symbol, recommendation)
                    successful_count += 1
                
            except Exception as e:
                logger.error(f"{symbol}: 分析失败: {e}")
            
            # 避免API频率限制
            await asyncio.sleep(1)
        
        logger.info(f"多时间框架回测分析完成: {successful_count}/{len(self.symbols)} 成功")
        
        # 生成分析报告
        await self._generate_backtest_report(recommendations)
        
        return recommendations
    
    async def _store_recommendation(self, symbol: str, recommendation: Dict):
        """存储推荐到Redis - 确保数据结构完整"""
        try:
            rec_key = self._get_threshold_rec_key(symbol)
            
            # 确保包含所有必需字段
            complete_recommendation = {
                'symbol': symbol,
                'optimal_timing_threshold': recommendation['optimal_timing_threshold'],
                'optimal_confidence_threshold': recommendation['optimal_confidence_threshold'],
                'stability_score': recommendation['stability_score'],
                'total_signals': recommendation['total_signals'],  # 确保这个字段存在
                'buy_signals': recommendation['buy_signals'],
                'sell_signals': recommendation['sell_signals'],
                'timeframe_performance': recommendation['timeframe_performance'],
                'short_term_metrics': recommendation.get('short_term_metrics', {}),
                'backtest_days': self.backtest_days,
                'last_updated': datetime.now().isoformat(),
                'combined_score': recommendation.get('combined_score', 0)
            }
            
            await self.data_processor.redis_client.setex(
                rec_key, 604800,  # 7天过期
                json.dumps(complete_recommendation, cls=NumpyEncoder, ensure_ascii=False)
            )
            logger.info(f"{symbol}: 阈值推荐已存储到Redis")
            
        except Exception as e:
            logger.error(f"{symbol}: 存储推荐失败: {e}")
    
    async def _generate_backtest_report(self, recommendations: Dict[str, Dict]):
        """生成多时间框架回测分析报告"""
        try:
            if not recommendations:
                return
            
            total_symbols = len(recommendations)
            
            # 计算整体统计
            stability_scores = [r['stability_score'] for r in recommendations.values()]
            total_signals = sum([r['total_signals'] for r in recommendations.values()])
            
            # 按时间框架统计
            timeframe_stats = {}
            for timeframe_minutes in self.analysis_timeframes:
                timeframe_name = self._get_timeframe_name(timeframe_minutes)
                success_rates = []
                profit_ratios = []
                drawdowns = []
                
                for rec in recommendations.values():
                    tf_data = rec.get('timeframe_performance', {}).get(timeframe_name, {})
                    if tf_data.get('total_signal_count', 0) > 0:
                        success_rates.append(tf_data.get('combined_success_rate', 0))
                        profit_ratios.append(tf_data.get('combined_profit_to_risk_ratio', 0))
                        drawdowns.append(tf_data.get('combined_avg_max_drawdown', 0))
                
                timeframe_stats[timeframe_name] = {
                    'avg_success_rate': round(np.mean(success_rates) if success_rates else 0, 3),
                    'avg_profit_to_risk_ratio': round(np.mean(profit_ratios) if profit_ratios else 0, 3),
                    'avg_max_drawdown': round(np.mean(drawdowns) if drawdowns else 0, 4)
                }
            
            report = {
                'timestamp': datetime.now().isoformat(),
                'backtest_period_days': self.backtest_days,
                'total_symbols_analyzed': total_symbols,
                'avg_stability_score': round(np.mean(stability_scores), 3),
                'total_backtest_signals': total_signals,
                'timeframe_statistics': timeframe_stats,
                'top_performers': []
            }
            
            # 找出表现最好的币种
            sorted_symbols = sorted(recommendations.items(), 
                                  key=lambda x: x[1]['stability_score'], reverse=True)
            
            for symbol, rec in sorted_symbols[:5]:  # 前5名
                report['top_performers'].append({
                    'symbol': symbol,
                    'stability_score': rec['stability_score'],
                    'total_signals': rec['total_signals'],
                    'optimal_timing_threshold': rec['optimal_timing_threshold'],
                    'optimal_confidence_threshold': rec['optimal_confidence_threshold']
                })
            
            # 存储报告
            await self.data_processor.redis_client.setex(
                'tet:multi_timeframe_backtest_report',
                86400,  # 24小时过期
                json.dumps(report, cls=NumpyEncoder, ensure_ascii=False)
            )
            
            logger.info(f"多时间框架回测报告: {total_symbols}币种 平均稳定性评分{np.mean(stability_scores):.3f} "
                       f"总信号{total_signals}")
            
        except Exception as e:
            logger.error(f"生成回测报告失败: {e}")

async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TET多时间框架回测阈值分析器')
    parser.add_argument('--symbol', type=str, help='分析单个币种')
    parser.add_argument('--days', type=int, default=30, help='回测天数')
    parser.add_argument('--show-detail', action='store_true', help='显示详细时间框架分析')
    
    args = parser.parse_args()
    
    logger.info("启动TET多时间框架回测阈值分析器...")
    
    async with BacktestThresholdAnalyzer() as analyzer:
        if args.days != 30:
            analyzer.backtest_days = args.days
        
        try:
            if args.symbol:
                # 分析单个币种
                symbol = args.symbol.upper()
                if "/" not in symbol:
                    symbol += "/USDT"
                
                recommendation = await analyzer.find_optimal_thresholds(symbol)
                if recommendation:
                    print(f"\n{symbol} 多时间框架回测结果:")
                    print(f"最佳阈值: T≥{recommendation['optimal_timing_threshold']} "
                          f"C≥{recommendation['optimal_confidence_threshold']}%")
                    print(f"稳定性评分: {recommendation['stability_score']:.3f}")
                    print(f"回测信号数: {recommendation['total_signals']} "
                          f"(买入:{recommendation['buy_signals']}, 卖出:{recommendation['sell_signals']})")
                    
                    if args.show_detail:
                        print("\n时间框架详细分析:")
                        for tf_name, tf_data in recommendation['timeframe_performance'].items():
                            print(f"{tf_name}: 信号{tf_data['total_signal_count']} "
                                  f"成功率{tf_data['combined_success_rate']:.1%} "
                                  f"收益风险比{tf_data['combined_profit_to_risk_ratio']:.2f} "
                                  f"平均回撤{tf_data['combined_avg_max_drawdown']:.2%}")
                else:
                    print(f"{symbol}: 无法生成推荐")
            else:
                # 分析所有币种
                await analyzer.analyze_all_symbols()
                
        except KeyboardInterrupt:
            logger.info("用户中断，正在退出...")

if __name__ == "__main__":
    asyncio.run(main())