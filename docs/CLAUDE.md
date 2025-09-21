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
python tests/quick_test.py

# Framework validation test
python tests/test_framework.py

# Numerical stability test
python tests/test_numerical_stability.py
```

### Core Analysis Scripts
```bash
# Main TET analysis (most complete)
python core/tet_analyzer.py --symbol BTC/USDT --days 365 --visualize

# Enhanced multi-timeframe analysis
python analysis/enhanced_analyzer.py --symbol BTC/USDT --timeframes 1h,4h,1d --days 180

# Historical signal backtest analysis
python analysis/signal_analyzer.py

# TET trading system backtest with enhanced risk management
python analysis/tet_backtest_enhanced.py --symbol BTC/USDT --days 90 --timeframe 1h
```

### Real-Time Monitoring
```bash
# Start complete monitoring services (Windows)
scripts/start_tet_services.bat

# Manual monitoring startup
python scripts/start_monitor.py --symbols default --timeframe 15m --days 30 --interval 30

# Real-time signals core
python services/real_time_signals.py
```

### Portfolio Analysis
```bash
# Multi-symbol portfolio analysis
python core/tet_analyzer.py --portfolio --symbols BTC/USDT,ETH/USDT,BNB/USDT --days 90 --visualize

# Default symbols portfolio
python core/tet_analyzer.py --portfolio --default-symbols --days 60 --save-plots
```

## High-Level Architecture

### Core Framework Structure
```
Framework Layer:
├── core/technical_indicators.py    # 40 trend + 12 emotion indicators
├── core/anchoring_mechanism.py     # Anchoring algorithm implementation
├── core/trend_emotion_framework.py # Main framework integration
├── core/data_processor.py          # Binance data fetching with caching
└── core/config.py                  # Unified configuration system
```

### Service Layer
```
Real-Time Services:
├── services/real_time_signals.py      # Integrated monitoring service
├── services/real_time_data_updater.py  # Background data fetching service
├── services/fast_scanner.py           # Rapid signal scanning service
├── services/signal_dashboard.py       # Real-time signal display
├── services/leaderboard_api.py        # FastAPI leaderboard service
└── services/volatility_monitor.py     # Volatility analysis service
```

### Analysis Layer
```
Analysis Applications:
├── core/tet_analyzer.py           # Primary analysis tool (most comprehensive)
├── analysis/enhanced_analyzer.py  # Multi-timeframe analysis
├── analysis/signal_analyzer.py    # Historical signal performance
├── analysis/tet_backtest_enhanced.py # Advanced backtest with dynamic risk management
└── scripts/start_monitor.py       # Real-time monitoring launcher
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
- `core/config.py`: Unified configuration system with .env support
- `.env.example`: Template for environment configuration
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
- `tests/quick_test.py`: Fast functionality validation
- `tests/test_framework.py`: Comprehensive framework testing
- `tests/test_numerical_stability.py`: Numerical edge case validation

## Important Development Notes

### Configuration Management
- **Environment Variables**: Use `.env` file for dynamic configuration management
- **API Credentials**: Binance API keys configured via environment variables
- **Proxy Settings**: HTTP/HTTPS proxy configuration available for restricted networks
- **Symbol Lists**: Multiple predefined symbol groups (default, DeFi, Layer1) in `core/config.py`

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
- **services/real_time_signals.py**: Comprehensive all-in-one monitoring with data fetching, signal calculation, and display
- **scripts/start_monitor.py**: Enhanced launcher for the integrated monitoring system
- Features: Built-in caching, direct API calls, unified signal processing

#### Decoupled Monitoring (Three-Service Architecture)
1. **services/real_time_data_updater.py**: Background data fetching and Redis caching service
2. **services/fast_scanner.py**: Rapid signal scanning reading from Redis cache
3. **services/signal_dashboard.py**: Real-time signal display panel reading from Redis

Each architecture serves different use cases:
- **Integrated**: Simpler deployment, self-contained, good for development/testing
- **Decoupled**: Better scalability, fault isolation, production-ready with service separation

### Backtest System
Enhanced backtest (`analysis/tet_backtest_enhanced.py`) features:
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