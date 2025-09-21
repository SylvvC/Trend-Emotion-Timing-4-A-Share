"""
Main Trend-Emotion-Timing Framework Integration Module
Combines all components to implement the complete framework
"""

import asyncio
import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime

from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism
from data_processor import CryptoDataProcessor

logger = logging.getLogger(__name__)

class TrendEmotionTimingFramework:
    """
    Complete Trend-Emotion-Timing Framework implementation
    """
    
    def __init__(self):
        self.technical_indicators = TechnicalIndicators()
        self.anchoring_mechanism = AnchoringMechanism()
        self.data_processor = None
        
        # Framework parameters
        self.trend_threshold = 0.5  # Threshold for significant trend
        self.emotion_threshold = 0.5  # Threshold for extreme emotion
        self.timing_buy_threshold = 1.0  # Strong buy signal threshold
        self.timing_sell_threshold = -1.0  # Strong sell signal threshold
    
    async def initialize(self):
        """Initialize the framework components"""
        self.data_processor = CryptoDataProcessor()
        await self.data_processor.initialize()
        logger.info("Trend-Emotion-Timing Framework initialized")
    
    async def cleanup(self):
        """Clean up framework components"""
        if self.data_processor:
            await self.data_processor.cleanup()
        logger.info("Framework cleanup completed")
    
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()
    
    def calculate_complete_indicators(self, market_data: Dict, 
                                    benchmark_data: Optional[Dict] = None) -> Dict:
        """
        Calculate all TET framework indicators for given market data
        
        Args:
            market_data: Processed market data dictionary
            benchmark_data: Optional benchmark data for ratio analysis
            
        Returns:
            Dictionary with all calculated indicators
        """
        if len(market_data['close']) == 0:
            return self._empty_indicators()
        
        # Calculate basic trend and emotion indicators
        trend_score = self.technical_indicators.calculate_trend_score(market_data['close'])
        emotion_index = self.technical_indicators.calculate_emotion_index(
            market_data['high'], market_data['low'], market_data['close']
        )
        
        # If benchmark data is provided, calculate joint trend score
        if benchmark_data and len(benchmark_data['close']) > 0:
            ratio_chart, ratio_trend = self.technical_indicators.calculate_ratio_trend_score(
                market_data['close'], benchmark_data['close']
            )
            joint_trend = self.technical_indicators.calculate_joint_trend_score(
                trend_score, ratio_trend
            )
            use_trend = joint_trend
        else:
            ratio_chart = None
            ratio_trend = None
            joint_trend = None
            use_trend = trend_score
        
        # Calculate anchored trend score
        anchored_trend = self.anchoring_mechanism.calculate_anchored_trend_score(
            use_trend, emotion_index
        )
        
        # Calculate timing indicator
        timing_indicator = self.anchoring_mechanism.calculate_timing_indicator(
            anchored_trend, emotion_index
        )
        
        # Generate signals
        signals = self._generate_signals(anchored_trend, emotion_index, timing_indicator)
        
        return {
            'trend_score': trend_score,
            'emotion_index': emotion_index,
            'ratio_chart': ratio_chart,
            'ratio_trend': ratio_trend,
            'joint_trend': joint_trend,
            'anchored_trend': anchored_trend,
            'timing_indicator': timing_indicator,
            'signals': signals,
            'datetime': market_data.get('datetime', None)
        }
    
    def _empty_indicators(self) -> Dict:
        """Return empty indicators structure"""
        return {
            'trend_score': np.array([]),
            'emotion_index': np.array([]),
            'ratio_chart': None,
            'ratio_trend': None,
            'joint_trend': None,
            'anchored_trend': np.array([]),
            'timing_indicator': np.array([]),
            'signals': [],
            'datetime': None
        }
    
    def _generate_signals(self, anchored_trend: np.ndarray, emotion_index: np.ndarray, 
                         timing_indicator: np.ndarray) -> List[Dict]:
        """
        Generate trading signals based on framework indicators
        
        Args:
            anchored_trend: Anchored trend scores
            emotion_index: Emotion indices
            timing_indicator: Timing indicators
            
        Returns:
            List of signal dictionaries
        """
        signals = []
        
        for i in range(len(timing_indicator)):
            if np.isnan(timing_indicator[i]):
                continue
                
            signal_dict = {
                'index': i,
                'anchored_trend': anchored_trend[i],
                'emotion_index': emotion_index[i],
                'timing_indicator': timing_indicator[i],
                'signal_type': self.anchoring_mechanism.get_signal_interpretation(timing_indicator[i])
            }
            
            # Add signal strength
            signal_dict['signal_strength'] = abs(timing_indicator[i])
            
            # Add trend and emotion classifications
            signal_dict['trend_classification'] = self._classify_trend(anchored_trend[i])
            signal_dict['emotion_classification'] = self._classify_emotion(emotion_index[i])
            
            signals.append(signal_dict)
        
        return signals
    
    def _classify_trend(self, trend_value: float) -> str:
        """Classify trend strength"""
        if np.isnan(trend_value):
            return "UNKNOWN"
        elif trend_value > self.trend_threshold:
            return "STRONG_UPTREND"
        elif trend_value > 0.1:
            return "WEAK_UPTREND"
        elif trend_value < -self.trend_threshold:
            return "STRONG_DOWNTREND"
        elif trend_value < -0.1:
            return "WEAK_DOWNTREND"
        else:
            return "SIDEWAYS"
    
    def _classify_emotion(self, emotion_value: float) -> str:
        """Classify market emotion"""
        if np.isnan(emotion_value):
            return "UNKNOWN"
        elif emotion_value > self.emotion_threshold:
            return "OVERBOUGHT"
        elif emotion_value > 0.2:
            return "SLIGHTLY_OVERBOUGHT"
        elif emotion_value < -self.emotion_threshold:
            return "OVERSOLD"
        elif emotion_value < -0.2:
            return "SLIGHTLY_OVERSOLD"
        else:
            return "NEUTRAL"
    
    async def analyze_symbol(self, symbol: str, days: int = 365,
                           benchmark_symbol: str = "BTC/USDT", timeframe: str = "1d") -> Dict:
        """
        Perform complete TET analysis for a single symbol
        
        Args:
            symbol: Trading symbol to analyze
            days: Number of days of historical data
            benchmark_symbol: Benchmark symbol for ratio analysis
            timeframe: Data timeframe for analysis

        Returns:
            Dictionary with complete analysis results
        """
        try:
            # Fetch market data
            logger.info(f"Analyzing {symbol} with {days} days of data...")
            
            symbol_data = await self.data_processor.fetch_historical_data(symbol, days, timeframe)
            
            if symbol_data.empty:
                logger.warning(f"No data available for {symbol}")
                return {'symbol': symbol, 'error': 'No data available'}
            
            # Fetch benchmark data if symbol is not the benchmark
            if symbol != benchmark_symbol:
                benchmark_data = await self.data_processor.get_benchmark_data(benchmark_symbol, days, timeframe)
                
                # Align data
                symbol_data, benchmark_data = self.data_processor.align_data_with_benchmark(
                    symbol_data, benchmark_data
                )
                
                if benchmark_data.empty:
                    logger.warning(f"Using {symbol} without benchmark comparison")
                    benchmark_processed = None
                else:
                    benchmark_processed = self.data_processor.process_market_data(benchmark_data)
            else:
                benchmark_processed = None
            
            # Process market data
            market_processed = self.data_processor.process_market_data(symbol_data)
            
            # Calculate all indicators
            indicators = self.calculate_complete_indicators(market_processed, benchmark_processed)
            
            # Add symbol metadata
            indicators['symbol'] = symbol
            indicators['data_points'] = len(symbol_data)
            indicators['date_range'] = {
                'start': symbol_data.index[0].isoformat(),
                'end': symbol_data.index[-1].isoformat()
            }
            
            # Calculate summary statistics
            indicators['summary'] = self._calculate_summary_stats(indicators)
            
            # Cache results with timeframe
            await self.data_processor.store_indicators_to_redis(symbol, indicators, timeframe)
            
            logger.info(f"Analysis completed for {symbol}")
            return indicators
            
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return {'symbol': symbol, 'error': str(e)}
    
    def _calculate_summary_stats(self, indicators: Dict) -> Dict:
        """Calculate summary statistics for the analysis"""
        summary = {}
        
        # Current values (most recent)
        if len(indicators['anchored_trend']) > 0:
            summary['current_anchored_trend'] = float(indicators['anchored_trend'][-1]) if not np.isnan(indicators['anchored_trend'][-1]) else None
            summary['current_emotion_index'] = float(indicators['emotion_index'][-1]) if not np.isnan(indicators['emotion_index'][-1]) else None
            summary['current_timing_indicator'] = float(indicators['timing_indicator'][-1]) if not np.isnan(indicators['timing_indicator'][-1]) else None
        
        # Signal distribution
        if indicators['signals']:
            signal_types = [s['signal_type'] for s in indicators['signals']]
            summary['signal_distribution'] = {
                signal_type: signal_types.count(signal_type)
                for signal_type in set(signal_types)
            }
            
            # Latest signal
            summary['latest_signal'] = indicators['signals'][-1]
        
        # Statistical measures
        valid_timing = indicators['timing_indicator'][~np.isnan(indicators['timing_indicator'])]
        if len(valid_timing) > 0:
            summary['timing_stats'] = {
                'mean': float(np.mean(valid_timing)),
                'std': float(np.std(valid_timing)),
                'min': float(np.min(valid_timing)),
                'max': float(np.max(valid_timing)),
                'strong_buy_signals': int(np.sum(valid_timing > 1.0)),
                'strong_sell_signals': int(np.sum(valid_timing < -1.0))
            }
        
        return summary
    
    async def analyze_portfolio(self, symbols: List[str], days: int = 365, 
                              benchmark_symbol: str = "BTC/USDT") -> Dict:
        """
        Analyze multiple symbols for portfolio optimization
        
        Args:
            symbols: List of symbols to analyze
            days: Number of days of historical data
            benchmark_symbol: Benchmark symbol
            
        Returns:
            Dictionary with portfolio analysis results
        """
        logger.info(f"Starting portfolio analysis for {len(symbols)} symbols")
        
        # Analyze all symbols
        results = {}
        for symbol in symbols:
            try:
                result = await self.analyze_symbol(symbol, days, benchmark_symbol)
                results[symbol] = result
                
                # Rate limiting
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Failed to analyze {symbol}: {e}")
                results[symbol] = {'symbol': symbol, 'error': str(e)}
        
        # Calculate portfolio-level metrics
        portfolio_summary = self._calculate_portfolio_summary(results)
        
        return {
            'individual_results': results,
            'portfolio_summary': portfolio_summary,
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def _calculate_portfolio_summary(self, results: Dict) -> Dict:
        """Calculate portfolio-level summary metrics"""
        successful_analyses = {k: v for k, v in results.items() if 'error' not in v}
        
        if not successful_analyses:
            return {'error': 'No successful analyses'}
        
        # Collect current signals
        current_signals = {}
        trend_distribution = {}
        
        for symbol, data in successful_analyses.items():
            if 'summary' in data and 'latest_signal' in data['summary']:
                latest = data['summary']['latest_signal']
                current_signals[symbol] = {
                    'signal_type': latest['signal_type'],
                    'timing_indicator': latest['timing_indicator'],
                    'trend_classification': latest['trend_classification'],
                    'emotion_classification': latest['emotion_classification']
                }
                
                # Count trend types
                trend_type = latest['trend_classification']
                trend_distribution[trend_type] = trend_distribution.get(trend_type, 0) + 1
        
        # Portfolio recommendations
        buy_candidates = [
            symbol for symbol, signal in current_signals.items()
            if signal['signal_type'] in ['BUY', 'STRONG_BUY']
        ]
        
        sell_candidates = [
            symbol for symbol, signal in current_signals.items()
            if signal['signal_type'] in ['SELL', 'STRONG_SELL']
        ]
        
        return {
            'total_symbols_analyzed': len(successful_analyses),
            'current_signals': current_signals,
            'trend_distribution': trend_distribution,
            'buy_candidates': buy_candidates,
            'sell_candidates': sell_candidates,
            'portfolio_signals': {
                'buy_candidates_count': len(buy_candidates),
                'sell_candidates_count': len(sell_candidates),
                'neutral_count': len(current_signals) - len(buy_candidates) - len(sell_candidates)
            }
        }

async def test_framework():
    """Test the complete framework"""
    logger.info("Testing complete Trend-Emotion-Timing Framework...")
    
    async with TrendEmotionTimingFramework() as framework:
        # Test single symbol analysis
        btc_result = await framework.analyze_symbol("BTC/USDT", days=90)
        
        if 'error' not in btc_result:
            logger.info(f"BTC Analysis Summary:")
            if 'summary' in btc_result:
                for key, value in btc_result['summary'].items():
                    logger.info(f"  {key}: {value}")
        
        # Test portfolio analysis
        test_symbols = ["BTC/USDT", "ETH/USDT"]
        portfolio_result = await framework.analyze_portfolio(test_symbols, days=60)
        
        logger.info(f"Portfolio Analysis:")
        if 'portfolio_summary' in portfolio_result:
            summary = portfolio_result['portfolio_summary']
            logger.info(f"  Buy candidates: {summary.get('buy_candidates', [])}")
            logger.info(f"  Sell candidates: {summary.get('sell_candidates', [])}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(test_framework())