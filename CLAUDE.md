# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

The Trend-Emotion-Timing (TET) Framework is a comprehensive cryptocurrency analysis system based on Dr. Oliver Reiss's research. It implements a unique approach that separates trend analysis from emotion measurement to improve trading signal accuracy.

### Core Concept
- **Trend-Emotion Separation**: Only evaluate trends during neutral market emotion states
- **Anchoring Mechanism**: Update trend judgments only when emotion index changes sign
- **Timing Indicator**: Combines trend strength and emotion state for precise buy/sell timing

## Essential Commands

### Development Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Quick functionality test
python quick_test.py

# Framework validation test
python test_framework.py

# Numerical stability test
python test_numerical_stability.py
```

### Core Analysis Scripts
```bash
# Main TET analysis (most complete)
python src/tet_analyzer.py --symbol BTC/USDT --days 365 --visualize

# Enhanced multi-timeframe analysis
python enhanced_analyzer.py --symbol BTC/USDT --timeframes 1h,4h,1d --days 180

# Historical signal backtest analysis
python signal_analyzer.py

# TET trading system backtest with enhanced risk management
python tet_backtest_enhanced.py --symbol BTC/USDT --days 90 --timeframe 1h
```

### Real-Time Monitoring
```bash
# Start complete monitoring services (Windows)
start_tet_services.bat

# Manual monitoring startup
python start_monitor.py --symbols default --timeframe 15m --days 30 --interval 30

# Real-time signals core
python real_time_signals.py
```

### Portfolio Analysis
```bash
# Multi-symbol portfolio analysis
python src/tet_analyzer.py --portfolio --symbols BTC/USDT,ETH/USDT,BNB/USDT --days 90 --visualize

# Default symbols portfolio
python src/tet_analyzer.py --portfolio --default-symbols --days 60 --save-plots
```

## High-Level Architecture

### Core Framework Structure
```
Framework Layer:
├── src/technical_indicators.py    # 40 trend + 12 emotion indicators
├── src/anchoring_mechanism.py     # Anchoring algorithm implementation
├── src/trend_emotion_framework.py # Main framework integration
└── src/data_processor.py          # Binance data fetching with caching
```

### Application Layer
```
Analysis Applications:
├── src/tet_analyzer.py           # Primary analysis tool (most comprehensive)
├── enhanced_analyzer.py          # Multi-timeframe analysis
├── signal_analyzer.py            # Historical signal performance
├── tet_backtest_enhanced.py      # Advanced backtest with dynamic risk management
└── start_monitor.py              # Real-time monitoring launcher
```

### Data Flow
1. **Data Acquisition**: `data_processor.py` fetches OHLCV data from Binance with Redis caching
2. **Indicator Calculation**: `technical_indicators.py` computes 52 technical indicators (40 trend + 12 emotion)
3. **Anchoring Process**: `anchoring_mechanism.py` implements the core TET anchoring logic
4. **Signal Generation**: Framework combines trends and emotions to generate timing signals
5. **Visualization**: `visualization.py` creates trend-emotion scatter plots and time series charts

### Signal Types and Thresholds
- **STRONG_BUY**: Timing Indicator > 1.0 (uptrend + oversold)
- **STRONG_SELL**: Timing Indicator < -1.0 (downtrend + overbought)
- **BUY/SELL**: Weaker directional signals
- **NEUTRAL**: No clear directional signal

### Key Configuration Files
- `src/config.py`: API keys, Redis connections, default symbols (contains sensitive data)
- `signal_config.py`: Monitoring parameters, symbol groups, thresholds
- `requirements.txt`: Python dependencies

### Redis Database Structure
- Database 0: Open Interest data
- Database 1: Liquidation data
- Database 2: Signal storage, signal history, position management
- Database 3: Order book data
- Database 4: Ticker data

#### Key Redis Data Types
- `tet:signal_history:{timeframe}`: Signal history for integrated monitoring
- `tet:futures:active_positions`: Active trading positions
- `tet:signal:{timeframe}:{symbol}`: Individual signal data
- `tet:leaderboard:{timeframe}:{type}`: Signal rankings (buy/sell/all)

### Testing Strategy
- `quick_test.py`: Fast functionality validation
- `test_framework.py`: Comprehensive framework testing
- `test_numerical_stability.py`: Numerical edge case validation

## Important Development Notes

### Configuration Management
- **API Credentials**: Binance API keys are configured in `src/config.py`
- **Proxy Settings**: HTTP/HTTPS proxy configuration available for restricted networks
- **Symbol Lists**: Multiple predefined symbol groups (default, DeFi, Layer1) in `signal_config.py`

### Data Caching
- Redis is used for intelligent caching to avoid redundant API calls
- Signal history is stored in Redis for both monitoring architectures
- Position management history is stored in Redis for futures trading
- Logs are written to `tet_analyzer.log` and `tet_signals.log`

### Visualization Control
- Add `--visualize` for interactive charts
- Add `--save-plots` to save charts as PNG files
- Charts include trend-emotion scatter plots and time series analysis

### Real-Time Architecture
The project includes two distinct monitoring architectures:

#### Integrated Monitoring (Single Process)
- **real_time_signals.py**: Comprehensive all-in-one monitoring with data fetching, signal calculation, and display
- **start_monitor.py**: Enhanced launcher for the integrated monitoring system
- Features: Built-in caching, direct API calls, unified signal processing

#### Decoupled Monitoring (Three-Service Architecture)
1. **real_time_data_updater.py**: Background data fetching and Redis caching service
2. **fast_scanner.py**: Rapid signal scanning reading from Redis cache
3. **signal_dashboard.py**: Real-time signal display panel reading from Redis

Each architecture serves different use cases:
- **Integrated**: Simpler deployment, self-contained, good for development/testing
- **Decoupled**: Better scalability, fault isolation, production-ready with service separation

### Backtest System
Enhanced backtest (`tet_backtest_enhanced.py`) features:
- ATR-based dynamic stop losses
- SAR trailing take profits
- Position sizing with max exposure limits
- Comprehensive performance metrics and visualization

### Symbol Management
Predefined symbol groups for different market sectors:
- `default`: Main cryptocurrencies including meme coins
- `defi`: DeFi protocol tokens
- `layer1`: Layer 1 blockchain platforms

This framework implements sophisticated quantitative analysis while maintaining modular, extensible architecture for cryptocurrency market analysis and algorithmic trading research.