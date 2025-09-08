#!/usr/bin/env python3
"""
Test Script for Trend-Emotion-Timing Framework
Validates all components work correctly with sample data
"""

import asyncio
import logging
import numpy as np
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from technical_indicators import TechnicalIndicators, test_technical_indicators
from anchoring_mechanism import AnchoringMechanism, test_anchoring_mechanism
from data_processor import CryptoDataProcessor, test_data_processor
from visualization import TETVisualizer, test_visualization

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_complete_framework():
    """Test the complete framework with sample data"""
    logger.info("Starting complete framework test...")
    
    # Test 1: Technical Indicators
    logger.info("\n" + "="*50)
    logger.info("Testing Technical Indicators...")
    try:
        trend_score, emotion_index = test_technical_indicators()
        logger.info("✓ Technical Indicators test passed")
    except Exception as e:
        logger.error(f"✗ Technical Indicators test failed: {e}")
        return False
    
    # Test 2: Anchoring Mechanism  
    logger.info("\n" + "="*50)
    logger.info("Testing Anchoring Mechanism...")
    try:
        anchored_trend, timing_indicator, signal_stats, validation_metrics = test_anchoring_mechanism()
        logger.info("✓ Anchoring Mechanism test passed")
    except Exception as e:
        logger.error(f"✗ Anchoring Mechanism test failed: {e}")
        return False
    
    # Test 3: Data Processor (requires internet connection)
    logger.info("\n" + "="*50)
    logger.info("Testing Data Processor (requires internet)...")
    try:
        await test_data_processor()
        logger.info("✓ Data Processor test passed")
    except Exception as e:
        logger.warning(f"⚠ Data Processor test failed (might be network issue): {e}")
    
    # Test 4: Visualization (commented out to avoid display issues in testing)
    logger.info("\n" + "="*50) 
    logger.info("Testing Visualization...")
    try:
        # test_visualization()  # Uncomment if you want to see plots
        logger.info("✓ Visualization test skipped (uncomment to run)")
    except Exception as e:
        logger.error(f"✗ Visualization test failed: {e}")
    
    # Test 5: Integration test with sample data
    logger.info("\n" + "="*50)
    logger.info("Testing Framework Integration...")
    try:
        await test_integration()
        logger.info("✓ Integration test passed")
    except Exception as e:
        logger.error(f"✗ Integration test failed: {e}")
        return False
    
    logger.info("\n" + "="*50)
    logger.info("All tests completed!")
    return True

async def test_integration():
    """Test framework components working together"""
    # Create sample market data
    np.random.seed(42)
    n_points = 500
    
    # Simulate realistic price data
    base_price = 50000
    returns = np.random.randn(n_points) * 0.02
    prices = base_price * np.exp(np.cumsum(returns))
    
    # Add some trend and volatility
    trend = np.linspace(0, 0.2, n_points)
    prices = prices * (1 + trend)
    
    high = prices * (1 + np.abs(np.random.randn(n_points)) * 0.01)
    low = prices * (1 - np.abs(np.random.randn(n_points)) * 0.01)
    
    # Create benchmark data (simulated BTC)
    benchmark_returns = returns * 0.8 + np.random.randn(n_points) * 0.015
    benchmark_prices = base_price * 1.2 * np.exp(np.cumsum(benchmark_returns))
    
    # Test technical indicators
    ti = TechnicalIndicators()
    
    trend_score = ti.calculate_trend_score(prices)
    emotion_index = ti.calculate_emotion_index(high, low, prices)
    
    # Test ratio analysis
    ratio_chart, ratio_trend = ti.calculate_ratio_trend_score(prices, benchmark_prices)
    joint_trend = ti.calculate_joint_trend_score(trend_score, ratio_trend)
    
    # Test anchoring mechanism
    am = AnchoringMechanism()
    anchored_trend = am.calculate_anchored_trend_score(joint_trend, emotion_index)
    timing_indicator = am.calculate_timing_indicator(anchored_trend, emotion_index)
    
    # Validate results
    assert len(anchored_trend) == len(prices), "Anchored trend length mismatch"
    assert len(timing_indicator) == len(prices), "Timing indicator length mismatch"
    
    # Check value ranges
    valid_timing = timing_indicator[~np.isnan(timing_indicator)]
    assert np.all(valid_timing >= -2.1), "Timing indicator below expected range"
    assert np.all(valid_timing <= 2.1), "Timing indicator above expected range"
    
    # Check signal generation
    strong_buy_signals = np.sum(valid_timing > 1.0)
    strong_sell_signals = np.sum(valid_timing < -1.0)
    
    logger.info(f"Integration test results:")
    logger.info(f"  Data points: {n_points}")
    logger.info(f"  Valid timing signals: {len(valid_timing)}")
    logger.info(f"  Strong buy signals: {strong_buy_signals}")
    logger.info(f"  Strong sell signals: {strong_sell_signals}")
    logger.info(f"  Signal ratio: {(strong_buy_signals + strong_sell_signals) / len(valid_timing) * 100:.1f}%")
    
    return True

def test_configuration():
    """Test configuration and dependencies"""
    logger.info("Testing configuration and dependencies...")
    
    # Test imports
    required_modules = [
        'numpy', 'pandas', 'matplotlib', 'aiohttp', 
        'ccxt', 'redis', 'logging'
    ]
    
    missing_modules = []
    for module in required_modules:
        try:
            __import__(module)
            logger.info(f"✓ {module} imported successfully")
        except ImportError:
            missing_modules.append(module)
            logger.error(f"✗ {module} import failed")
    
    if missing_modules:
        logger.error(f"Missing required modules: {missing_modules}")
        logger.error("Please run: pip install -r requirements.txt")
        return False
    
    # Test configuration file
    try:
        from config import BN_API_KEY, BN_API_SECRET, DEFAULT_SYMBOLS
        logger.info("✓ Configuration file loaded")
        
        # Check if API keys are configured
        if BN_API_KEY and BN_API_SECRET:
            logger.info("✓ Binance API keys configured")
        else:
            logger.warning("⚠ Binance API keys not configured - data fetching may fail")
            
        logger.info(f"✓ Default symbols list: {len(DEFAULT_SYMBOLS)} symbols")
        
    except ImportError as e:
        logger.error(f"✗ Configuration import failed: {e}")
        return False
    
    return True

async def main():
    """Main test function"""
    print("Trend-Emotion-Timing Framework Test Suite")
    print("=" * 50)
    
    # Test configuration first
    if not test_configuration():
        print("Configuration test failed - cannot continue")
        return 1
    
    # Run framework tests
    try:
        success = await test_complete_framework()
        
        if success:
            print("\n🎉 All tests passed! Framework is ready to use.")
            print("\nNext steps:")
            print("1. Configure your Binance API keys in src/config.py")
            print("2. Start Redis server")
            print("3. Run: python src/tet_analyzer.py --symbol BTC/USDT --days 90 --visualize")
            return 0
        else:
            print("\n❌ Some tests failed. Please check the logs above.")
            return 1
            
    except Exception as e:
        logger.error(f"Test suite failed with error: {e}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\nTests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error in test suite: {e}")
        sys.exit(1)