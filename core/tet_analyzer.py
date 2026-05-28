#!/usr/bin/env python3
"""
Main Execution Script for Trend-Emotion-Timing (TET) Framework
Implementation of Dr. Oliver Reiss's Trend-Emotion-Timing research — A-share edition

Usage:
    python tet_analyzer.py --symbol 300750 --days 900
    python tet_analyzer.py --portfolio --symbols 300750,002594,300274,601012 --days 900
    python tet_analyzer.py --symbol 300750 --benchmark sh000300 --visualize
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path
from typing import List
import matplotlib.pyplot as plt

from trend_emotion_framework import TrendEmotionTimingFramework
from visualization import TETVisualizer
from config import DEFAULT_SYMBOLS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('tet_analyzer.log')
    ]
)
logger = logging.getLogger(__name__)

class TETAnalyzer:
    """
    Main application class for TET analysis
    """
    
    def __init__(self):
        self.framework = None
        self.visualizer = TETVisualizer()
    
    async def __aenter__(self):
        self.framework = TrendEmotionTimingFramework()
        await self.framework.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.framework:
            await self.framework.cleanup()
    
    async def analyze_single_symbol(self, symbol: str, days: int, benchmark: str,
                                  visualize: bool = False, save_plots: bool = False) -> None:
        """
        Analyze a single A-share symbol
        
        Args:
            symbol: Trading symbol to analyze
            days: Number of days of historical data
            benchmark: Benchmark symbol for comparison
            visualize: Whether to create visualizations
            save_plots: Whether to save plots to files
        """
        logger.info(f"Starting analysis for {symbol}")
        logger.info(f"Parameters: {days} days, benchmark: {benchmark}")
        
        try:
            # Perform analysis
            result = await self.framework.analyze_symbol(symbol, days, benchmark)
            
            if 'error' in result:
                logger.error(f"Analysis failed for {symbol}: {result['error']}")
                return
            
            # Print summary
            self._print_analysis_summary(result)
            
            # Create visualizations if requested
            if visualize:
                await self._create_single_symbol_visualizations(result, save_plots)
                
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            raise
    
    async def analyze_portfolio(self, symbols: List[str], days: int, benchmark: str,
                              visualize: bool = False, save_plots: bool = False) -> None:
        """
        Analyze a portfolio of cryptocurrency symbols
        
        Args:
            symbols: List of trading symbols to analyze
            days: Number of days of historical data
            benchmark: Benchmark symbol for comparison
            visualize: Whether to create visualizations
            save_plots: Whether to save plots to files
        """
        logger.info(f"Starting portfolio analysis for {len(symbols)} symbols")
        logger.info(f"Symbols: {', '.join(symbols[:10])}{'...' if len(symbols) > 10 else ''}")
        logger.info(f"Parameters: {days} days, benchmark: {benchmark}")
        
        try:
            # Perform portfolio analysis
            result = await self.framework.analyze_portfolio(symbols, days, benchmark)
            
            # Print portfolio summary
            self._print_portfolio_summary(result)
            
            # Create visualizations if requested
            if visualize:
                await self._create_portfolio_visualizations(result, save_plots)
                
        except Exception as e:
            logger.error(f"Error in portfolio analysis: {e}")
            raise
    
    def _print_analysis_summary(self, result: dict) -> None:
        """Print analysis summary to console"""
        symbol = result.get('symbol', 'Unknown')
        
        print(f"\n{'='*60}")
        print(f"TREND-EMOTION-TIMING ANALYSIS FOR {symbol}")
        print(f"{'='*60}")
        
        if 'summary' not in result:
            print("No analysis summary available")
            return
        
        summary = result['summary']
        
        # Current values
        print(f"\nCURRENT INDICATORS:")
        print(f"├─ Anchored Trend Score: {summary.get('current_anchored_trend', 'N/A'):.3f}")
        print(f"├─ Emotion Index:        {summary.get('current_emotion_index', 'N/A'):.3f}")
        print(f"└─ Timing Indicator:     {summary.get('current_timing_indicator', 'N/A'):.3f}")
        
        # Latest signal
        if 'latest_signal' in summary:
            signal = summary['latest_signal']
            print(f"\nLATEST SIGNAL:")
            print(f"├─ Signal Type:      {signal.get('signal_type', 'N/A')}")
            print(f"├─ Signal Strength:  {signal.get('signal_strength', 'N/A'):.3f}")
            print(f"├─ Trend Class:      {signal.get('trend_classification', 'N/A')}")
            print(f"└─ Emotion Class:    {signal.get('emotion_classification', 'N/A')}")
        
        # Statistical summary
        if 'timing_stats' in summary:
            stats = summary['timing_stats']
            print(f"\nSTATISTICAL SUMMARY:")
            print(f"├─ Mean Timing:      {stats.get('mean', 'N/A'):.3f}")
            print(f"├─ Std Deviation:    {stats.get('std', 'N/A'):.3f}")
            print(f"├─ Range:           [{stats.get('min', 'N/A'):.3f}, {stats.get('max', 'N/A'):.3f}]")
            print(f"├─ Strong Buy Signals: {stats.get('strong_buy_signals', 'N/A')}")
            print(f"└─ Strong Sell Signals: {stats.get('strong_sell_signals', 'N/A')}")
        
        # Data info
        print(f"\nDATA INFO:")
        print(f"├─ Data Points:      {result.get('data_points', 'N/A')}")
        if 'date_range' in result:
            date_range = result['date_range']
            print(f"├─ Start Date:       {date_range.get('start', 'N/A')[:10]}")
            print(f"└─ End Date:         {date_range.get('end', 'N/A')[:10]}")
        
        print(f"\n{'='*60}")
    
    def _print_portfolio_summary(self, result: dict) -> None:
        """Print portfolio analysis summary to console"""
        
        print(f"\n{'='*70}")
        print(f"PORTFOLIO TREND-EMOTION-TIMING ANALYSIS")
        print(f"{'='*70}")
        
        if 'portfolio_summary' not in result:
            print("No portfolio summary available")
            return
        
        summary = result['portfolio_summary']
        
        # Overall statistics
        print(f"\nPORTFOLIO OVERVIEW:")
        print(f"├─ Symbols Analyzed:     {summary.get('total_symbols_analyzed', 'N/A')}")
        
        if 'portfolio_signals' in summary:
            signals = summary['portfolio_signals']
            print(f"├─ Buy Candidates:       {signals.get('buy_candidates_count', 0)}")
            print(f"├─ Sell Candidates:      {signals.get('sell_candidates_count', 0)}")
            print(f"└─ Neutral Positions:    {signals.get('neutral_count', 0)}")
        
        # Trend distribution
        if 'trend_distribution' in summary:
            print(f"\nTREND DISTRIBUTION:")
            for trend_type, count in summary['trend_distribution'].items():
                print(f"├─ {trend_type}: {count}")
        
        # Buy candidates
        if 'buy_candidates' in summary and summary['buy_candidates']:
            print(f"\nTOP BUY CANDIDATES:")
            for i, symbol in enumerate(summary['buy_candidates'][:10], 1):
                print(f"├─ {i:2d}. {symbol}")
        
        # Sell candidates
        if 'sell_candidates' in summary and summary['sell_candidates']:
            print(f"\nTOP SELL CANDIDATES:")
            for i, symbol in enumerate(summary['sell_candidates'][:10], 1):
                print(f"├─ {i:2d}. {symbol}")
        
        # Individual symbol details (top performers)
        if 'current_signals' in summary:
            strong_signals = {
                symbol: data for symbol, data in summary['current_signals'].items()
                if data['signal_type'] in ['STRONG_BUY', 'STRONG_SELL']
            }
            
            if strong_signals:
                print(f"\nSTRONG SIGNALS DETAIL:")
                for symbol, data in list(strong_signals.items())[:10]:
                    signal_type = data['signal_type']
                    timing = data['timing_indicator']
                    trend = data['trend_classification']
                    emotion = data['emotion_classification']
                    print(f"├─ {symbol}: {signal_type} (Timing: {timing:.2f}, {trend}, {emotion})")
        
        print(f"\n{'='*70}")
    
    async def _create_single_symbol_visualizations(self, result: dict, save_plots: bool) -> None:
        """Create visualizations for single symbol analysis"""
        symbol = result.get('symbol', 'Unknown')
        
        try:
            # Trend-Emotion scatter plot
            fig1 = self.visualizer.create_trend_emotion_scatter(
                result, symbol, 
                f"plots/{symbol.replace('/', '_')}_trend_emotion.png" if save_plots else None
            )
            
            # Time series plot
            fig2 = self.visualizer.create_time_series_plot(
                result, symbol,
                f"plots/{symbol.replace('/', '_')}_time_series.png" if save_plots else None
            )
            
            # Signal performance chart
            fig3 = self.visualizer.create_signal_performance_chart(
                result, symbol,
                f"plots/{symbol.replace('/', '_')}_signals.png" if save_plots else None
            )
            
            if not save_plots:
                plt.show()
            
            logger.info(f"Created visualizations for {symbol}")
            
        except Exception as e:
            logger.error(f"Error creating visualizations for {symbol}: {e}")
    
    async def _create_portfolio_visualizations(self, result: dict, save_plots: bool) -> None:
        """Create visualizations for portfolio analysis"""
        try:
            # Portfolio overview
            fig = self.visualizer.create_portfolio_overview(
                result,
                "plots/portfolio_overview.png" if save_plots else None
            )
            
            if not save_plots:
                plt.show()
            
            logger.info("Created portfolio visualizations")
            
        except Exception as e:
            logger.error(f"Error creating portfolio visualizations: {e}")

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Trend-Emotion-Timing (TET) Framework for A-Share Analysis",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze single symbol (CATL)
  python tet_analyzer.py --symbol 300750 --days 900 --visualize

  # Analyze portfolio
  python tet_analyzer.py --portfolio --symbols 300750,002594,300274,601012 --days 900

  # Use custom benchmark (SSE Composite instead of CSI 300)
  python tet_analyzer.py --symbol 300750 --benchmark sh000001 --days 900

  # Analyze default A-share symbols
  python tet_analyzer.py --portfolio --default-symbols --days 30 --save-plots
        """
    )
    
    # Analysis mode
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument('--symbol', type=str, help='Single symbol to analyze')
    mode_group.add_argument('--portfolio', action='store_true', help='Portfolio analysis mode')
    
    # Symbol specification
    parser.add_argument('--symbols', type=str, 
                       help='Comma-separated list of symbols for portfolio analysis')
    parser.add_argument('--default-symbols', action='store_true',
                       help='Use default symbol list from config')
    
    # Analysis parameters
    parser.add_argument('--days', type=int, default=365,
                       help='Number of days of historical data (default: 365)')
    parser.add_argument('--benchmark', type=str, default='sh000300',
                       help='Benchmark index for comparison (default: sh000300 CSI 300)')
    
    # Visualization options
    parser.add_argument('--visualize', action='store_true',
                       help='Create visualizations')
    parser.add_argument('--save-plots', action='store_true',
                       help='Save plots to files instead of displaying')
    
    # Logging
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Enable verbose logging')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='Quiet mode - minimal output')
    
    return parser.parse_args()

def setup_logging(verbose: bool, quiet: bool) -> None:
    """Setup logging configuration"""
    if quiet:
        logging.getLogger().setLevel(logging.ERROR)
    elif verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    else:
        logging.getLogger().setLevel(logging.INFO)

def setup_directories() -> None:
    """Create necessary directories"""
    Path("plots").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)

async def main():
    """Main application entry point"""
    args = parse_arguments()
    
    # Setup
    setup_logging(args.verbose, args.quiet)
    setup_directories()
    
    logger.info("Starting Trend-Emotion-Timing (TET) Analysis")
    logger.info(f"Analysis mode: {'Portfolio' if args.portfolio else 'Single Symbol'}")
    
    async with TETAnalyzer() as analyzer:
        try:
            if args.symbol:
                # Single symbol analysis
                await analyzer.analyze_single_symbol(
                    symbol=args.symbol,
                    days=args.days,
                    benchmark=args.benchmark,
                    visualize=args.visualize,
                    save_plots=args.save_plots
                )
                
            elif args.portfolio:
                # Portfolio analysis
                if args.default_symbols:
                    symbols = DEFAULT_SYMBOLS[:20]  # Use first 20 default symbols
                elif args.symbols:
                    symbols = [s.strip() for s in args.symbols.split(',')]
                else:
                    logger.error("Portfolio mode requires --symbols or --default-symbols")
                    return 1
                
                await analyzer.analyze_portfolio(
                    symbols=symbols,
                    days=args.days,
                    benchmark=args.benchmark,
                    visualize=args.visualize,
                    save_plots=args.save_plots
                )
            
            logger.info("Analysis completed successfully")
            return 0
            
        except KeyboardInterrupt:
            logger.info("Analysis interrupted by user")
            return 1
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            if args.verbose:
                logger.exception("Full traceback:")
            return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)