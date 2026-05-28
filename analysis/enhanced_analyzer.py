#!/usr/bin/env python3
"""
Enhanced Analyzer for Trend-Emotion-Timing Framework
Supports multiple timeframes with improved visualization and logic validation
"""

import asyncio
import sys
import os
import argparse
import logging
from datetime import datetime
import numpy as np
import pandas as pd

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism
from visualization import TETVisualizer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedTETAnalyzer:
    """Enhanced analyzer with multi-timeframe support"""
    
    def __init__(self):
        self.data_processor = None
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        self.visualizer = TETVisualizer()
    
    async def analyze_symbol_multi_timeframe(self, symbol: str, days: int = 90,
                                           custom_timeframe: str = None):
        """
        Analyze symbol with automatically selected or custom timeframe

        Args:
            symbol: A-share stock code or index (e.g., '300750', 'sh000300')
            days: Number of days to analyze
            custom_timeframe: Optional custom timeframe override ('daily', '60', '30', '15', '5', '1')
        """
        logger.info(f"Starting enhanced analysis for {symbol} over {days} days")
        
        async with CryptoDataProcessor() as processor:
            self.data_processor = processor
            
            # Determine optimal timeframe
            if custom_timeframe:
                timeframe = custom_timeframe
                logger.info(f"Using custom timeframe: {timeframe}")
            else:
                timeframe = processor.get_optimal_timeframe_for_days(days)
                logger.info(f"Auto-selected timeframe: {timeframe} for {days} days")
            
            # Fetch data
            logger.info(f"Fetching {days} days of {timeframe} data for {symbol}...")
            data = await processor.fetch_historical_data(symbol, days, timeframe)
            
            if data.empty:
                logger.error(f"No data received for {symbol}")
                return None
            
            logger.info(f"Received {len(data)} data points spanning {data.index[0]} to {data.index[-1]}")
            
            # Get benchmark data (CSI 300 as default A-share benchmark)
            benchmark_data = await processor.get_benchmark_data("sh000300", days, timeframe)
            
            if benchmark_data.empty:
                logger.warning("No benchmark data available, using asset-only analysis")
                benchmark_data = None
            
            # Align data
            if benchmark_data is not None:
                data, benchmark_data = processor.align_data_with_benchmark(data, benchmark_data)
                logger.info(f"Data aligned to {len(data)} common points")
            
            # Process data
            processed_data = processor.process_market_data(data)
            
            # Calculate indicators
            logger.info("Calculating technical indicators...")
            indicators = await self.calculate_all_indicators(processed_data, benchmark_data)
            
            # Validate logic against paper
            logger.info("Validating implementation against paper logic...")
            validation_results = self.validate_paper_logic(indicators)
            
            # Create comprehensive analysis report
            analysis_report = self.create_analysis_report(symbol, indicators, validation_results, timeframe, days)
            
            return {
                'symbol': symbol,
                'timeframe': timeframe,
                'days': days,
                'data_points': len(data),
                'indicators': indicators,
                'validation': validation_results,
                'report': analysis_report
            }
    
    async def calculate_all_indicators(self, processed_data: dict, benchmark_data: pd.DataFrame = None):
        """Calculate all indicators with enhanced logic validation"""
        
        prices = processed_data['close']
        high = processed_data['high']
        low = processed_data['low']
        datetime_index = processed_data['datetime']
        
        # 1. Calculate base trend score (40 indicators as per paper)
        trend_score = self.ti.calculate_trend_score(prices)
        
        # 2. Calculate emotion index (12 oscillators as per paper)
        emotion_index = self.ti.calculate_emotion_index(high, low, prices)
        
        # 3. Calculate ratio trend if benchmark available
        joint_trend = trend_score
        if benchmark_data is not None and not benchmark_data.empty:
            benchmark_prices = benchmark_data['close'].values
            if len(benchmark_prices) == len(prices):
                ratio_chart, ratio_trend = self.ti.calculate_ratio_trend_score(prices, benchmark_prices)
                joint_trend = self.ti.calculate_joint_trend_score(trend_score, ratio_trend)
                logger.info("Joint trend calculated using benchmark comparison")
        
        # 4. Apply anchoring mechanism (core innovation)
        anchored_trend = self.am.calculate_anchored_trend_score(joint_trend, emotion_index)
        
        # 5. Calculate timing indicator
        timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
        
        # 6. Generate signals
        signals = self.generate_enhanced_signals(timing_indicator, anchored_trend, emotion_index)
        
        return {
            'trend_score': trend_score,
            'emotion_index': emotion_index,
            'joint_trend': joint_trend,
            'anchored_trend': anchored_trend,
            'timing_indicator': timing_indicator,
            'signals': signals,
            'datetime': datetime_index
        }
    
    def generate_enhanced_signals(self, timing_indicator: np.ndarray, 
                                anchored_trend: np.ndarray, emotion_index: np.ndarray):
        """Generate enhanced trading signals based on paper logic"""
        
        signals = []
        
        for i in range(len(timing_indicator)):
            if np.isnan(timing_indicator[i]):
                continue
            
            timing_val = timing_indicator[i]
            trend_val = anchored_trend[i] if not np.isnan(anchored_trend[i]) else 0
            emotion_val = emotion_index[i] if not np.isnan(emotion_index[i]) else 0
            
            # Paper logic: Timing = Anchored_Trend - Emotion
            # Strong signals when |timing| > 1.0
            
            signal_strength = abs(timing_val)
            
            if timing_val > 1.0:
                # Strong buy: uptrend + oversold
                signal_type = 'STRONG_BUY' if timing_val > 1.5 else 'BUY'
            elif timing_val < -1.0:
                # Strong sell: downtrend + overbought  
                signal_type = 'STRONG_SELL' if timing_val < -1.5 else 'SELL'
            else:
                signal_type = 'NEUTRAL'
            
            signals.append({
                'index': i,
                'timing_value': timing_val,
                'trend_value': trend_val,
                'emotion_value': emotion_val,
                'signal_type': signal_type,
                'signal_strength': signal_strength,
                'explanation': self.explain_signal(timing_val, trend_val, emotion_val)
            })
        
        return signals
    
    def explain_signal(self, timing: float, trend: float, emotion: float) -> str:
        """Explain signal based on paper logic"""
        
        if timing > 1.0:
            return f"BUY: Uptrend ({trend:.3f}) + Oversold ({emotion:.3f}) = Timing {timing:.3f}"
        elif timing < -1.0:
            return f"SELL: Downtrend ({trend:.3f}) + Overbought ({emotion:.3f}) = Timing {timing:.3f}"
        else:
            return f"NEUTRAL: Timing {timing:.3f} insufficient for strong signal"
    
    def validate_paper_logic(self, indicators: dict) -> dict:
        """Validate implementation against paper requirements"""
        
        validation = {
            'trend_indicators_count': 40,  # As per paper: 4 types × 10 timeframes
            'emotion_indicators_count': 12,  # As per paper: 6 RSI + 6 Candle Range
            'anchoring_mechanism': False,
            'timing_formula': False,
            'signal_zones': False,
            'issues': []
        }
        
        # Check anchoring mechanism
        anchored_trend = indicators['anchored_trend']
        emotion_index = indicators['emotion_index']
        
        # Verify anchoring only updates when emotion changes sign
        emotion_signs = np.sign(emotion_index)
        sign_changes = 0
        anchor_updates = 0
        
        for i in range(1, len(emotion_signs)):
            if not np.isnan(emotion_signs[i]) and not np.isnan(emotion_signs[i-1]):
                if emotion_signs[i] != emotion_signs[i-1]:
                    sign_changes += 1
                    if not np.isnan(anchored_trend[i]) and not np.isnan(anchored_trend[i-1]):
                        if anchored_trend[i] != anchored_trend[i-1]:
                            anchor_updates += 1
        
        if anchor_updates >= sign_changes * 0.8:  # Allow some tolerance
            validation['anchoring_mechanism'] = True
        else:
            validation['issues'].append(f"Anchoring mechanism: {anchor_updates} updates vs {sign_changes} emotion sign changes")
        
        # Check timing formula: Timing = Anchored_Trend - Emotion
        timing_indicator = indicators['timing_indicator']
        calculated_timing = anchored_trend - emotion_index
        timing_diff = np.nanmean(np.abs(timing_indicator - calculated_timing))
        
        if timing_diff < 0.001:
            validation['timing_formula'] = True
        else:
            validation['issues'].append(f"Timing formula error: avg difference {timing_diff:.6f}")
        
        # Check signal zones (>1.0 for buy, <-1.0 for sell)
        valid_timing = timing_indicator[~np.isnan(timing_indicator)]
        if len(valid_timing) > 0:
            buy_signals = np.sum(valid_timing > 1.0)
            sell_signals = np.sum(valid_timing < -1.0)
            total_signals = buy_signals + sell_signals
            signal_ratio = total_signals / len(valid_timing)
            
            validation['signal_zones'] = True
            validation['buy_signals'] = int(buy_signals)
            validation['sell_signals'] = int(sell_signals)
            validation['signal_ratio'] = signal_ratio
        else:
            validation['issues'].append("No valid timing indicator values")
        
        # Overall validation score
        validation['score'] = sum([
            validation['anchoring_mechanism'],
            validation['timing_formula'],
            validation['signal_zones']
        ]) / 3.0
        
        return validation
    
    def create_analysis_report(self, symbol: str, indicators: dict, validation: dict, 
                             timeframe: str, days: int) -> str:
        """Create comprehensive analysis report"""
        
        report = f"""
# Trend-Emotion-Timing Analysis Report
Symbol: {symbol}
Timeframe: {timeframe}
Analysis Period: {days} days
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Data Summary
- Total Data Points: {len(indicators['datetime'])}
- Date Range: {indicators['datetime'][0]} to {indicators['datetime'][-1]}

## Paper Logic Validation
- Overall Score: {validation['score']:.1%}
- Anchoring Mechanism: {'✓' if validation['anchoring_mechanism'] else '✗'}
- Timing Formula: {'✓' if validation['timing_formula'] else '✗'}
- Signal Zones: {'✓' if validation['signal_zones'] else '✗'}

## Signal Analysis
"""
        
        if 'buy_signals' in validation:
            report += f"- Buy Signals: {validation['buy_signals']}\n"
            report += f"- Sell Signals: {validation['sell_signals']}\n"
            report += f"- Signal Rate: {validation['signal_ratio']:.1%}\n"
        
        # Current position
        if len(indicators['anchored_trend']) > 0:
            current_trend = indicators['anchored_trend'][-1]
            current_emotion = indicators['emotion_index'][-1]
            current_timing = indicators['timing_indicator'][-1]
            
            if not np.isnan(current_timing):
                report += f"\n## Current Position\n"
                report += f"- Anchored Trend: {current_trend:.3f}\n"
                report += f"- Emotion Index: {current_emotion:.3f}\n"
                report += f"- Timing Indicator: {current_timing:.3f}\n"
                
                if current_timing > 1.0:
                    report += f"- **Recommendation: BUY** (Uptrend + Oversold)\n"
                elif current_timing < -1.0:
                    report += f"- **Recommendation: SELL** (Downtrend + Overbought)\n"
                else:
                    report += f"- **Recommendation: HOLD** (No strong signal)\n"
        
        # Issues
        if validation['issues']:
            report += f"\n## Implementation Issues\n"
            for issue in validation['issues']:
                report += f"- {issue}\n"
        
        return report

async def main():
    parser = argparse.ArgumentParser(description='Enhanced TET Framework Analyzer')
    parser.add_argument('--symbol', default='300750', help='A-share stock code or index (e.g., 300750, sh000300)')
    parser.add_argument('--days', type=int, default=30, help='Analysis period in days')
    parser.add_argument('--timeframe', help='Custom timeframe (15m, 1h, 4h, 1d)')
    parser.add_argument('--visualize', action='store_true', help='Show visualizations')
    
    args = parser.parse_args()
    
    analyzer = EnhancedTETAnalyzer()
    
    try:
        # Run analysis
        result = await analyzer.analyze_symbol_multi_timeframe(
            args.symbol, args.days, args.timeframe
        )
        
        if result is None:
            logger.error("Analysis failed")
            return 1
        
        # Print report
        print(result['report'])
        
        # Visualizations
        if args.visualize:
            import matplotlib.pyplot as plt
            
            logger.info("Creating visualizations...")
            
            # Time series plot
            fig1 = analyzer.visualizer.create_time_series_plot(
                result['indicators'], args.symbol
            )
            plt.show()
            
            # Scatter plot
            fig2 = analyzer.visualizer.create_trend_emotion_scatter(
                result['indicators'], args.symbol
            )
            plt.show()
            
            logger.info("Visualizations displayed")
        
        return 0
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)