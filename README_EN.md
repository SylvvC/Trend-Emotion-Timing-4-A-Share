# Trend-Emotion-Timing (TET) Trading System

[![Paper](https://img.shields.io/badge/Paper-Reiss%202025-blue)](assets/2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf)
[![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)]()
[![React](https://img.shields.io/badge/React-19.1-61DAFB)]()
[![License](https://img.shields.io/badge/License-MIT-yellow)]()

> This project is a complete implementation and replication of Dr. Oliver Reiss's (CFTe, MFTA) academic paper "*Trend-Emotion-Timing*" published in 2025. Submitted for the NAAIM Founders Award 2025, this research introduces an innovative quantitative trading framework that addresses the core contradiction in trend-following strategies: short-term mean reversion versus medium-term momentum effects.

[中文文档](README.md) | **English**

## 📖 Core Thesis of the Paper

The paper comprehensively describes two key characteristics of market behavior:

### The Paradox of Market Behavior
- **Short-term (< 1 month)**: Prices tend to mean revert
- **Medium-term (1 month - 2 years)**: Prices exhibit momentum effects

### Core Problem
Traditional trend-following strategies generate signals during overbought or oversold conditions, leading to:
- Buy signals at price peaks (overbought)
- Sell signals at price troughs (oversold)
- Short-term mean reversion negating long-term trend advantages

### The Solution
The paper proposes four innovative indicators:

1. **Trend-Score**
   - Voting system based on 40 trend-following indicators
   - 4 indicator types with 10 different timeframes each
   - Range: -1.0 (strong downtrend) to +1.0 (strong uptrend)

2. **Emotion-Index**
   - Based on 12 technical oscillators
   - Measures short-term overbought/oversold conditions
   - Range: -1.0 (oversold) to +1.0 (overbought)

3. **Anchored-Trend-Score**
   - Evaluates trend during emotionally neutral moments (Emotion-Index ≈ 0)
   - Avoids emotional decision-making
   - Solves the pro-cyclical signal problem

4. **Timing-Indicator**
   - Formula: `Anchored-Trend-Score - Emotion-Index`
   - Identifies "pullbacks in uptrends" or "bounces in downtrends"
   - |Timing-Indicator| > 1.0 indicates good trading opportunities

## 🌟 Project Features

### 1. Complete Paper Replication
- ✅ All 40 trend indicators implemented (RoC, SMA, Crossover, Linear Regression)
- ✅ All 12 emotion indicators implemented (RSI, Candle Range)
- ✅ Benchmarking (Relative Strength Analysis)
- ✅ Anchoring mechanism
- ✅ Portfolio Optimization (based on Markowitz-Sharpe theory)

### 2. Adaptation from Stock to Cryptocurrency Markets
- 📈 Original paper uses S&P 500 constituents (2015-2024)
- 🪙 This project adapts to cryptocurrency markets (Binance)
- ⚡ Real-time data stream processing
- 🔄 Multi-timeframe analysis (1m, 5m, 15m, 1h, 4h, 1d)

### 3. Production-Grade Real-Time System
- 🌐 Real-time WebSocket data streams
- 📊 Real-time signal calculation and broadcasting
- 💾 Redis data caching
- 🎯 Discord/Telegram notifications
- 📱 Modern web frontend

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                         │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────┐   │
│  │  Dashboard  │  │   Charts    │  │  Signal Monitor  │   │
│  └─────────────┘  └─────────────┘  └──────────────────┘   │
└───────────────────────────────┬─────────────────────────────┘
                                │ REST API
┌───────────────────────────────┴─────────────────────────────┐
│                    Backend Services (Python)                 │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │  Frontend API    │  │  Signal Scanner  │                │
│  │  (FastAPI)       │  │  (Real-time)     │                │
│  └──────────────────┘  └──────────────────┘                │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │  Data Updaters   │  │  TET Analyzer    │                │
│  │  (WebSocket)     │  │  (Core Logic)    │                │
│  └──────────────────┘  └──────────────────┘                │
└───────────────────────────────┬─────────────────────────────┘
                                │
┌───────────────────────────────┴─────────────────────────────┐
│                        Data Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │    Redis     │  │   Binance    │  │  Historical Data │  │
│  │   (Cache)    │  │   WebSocket  │  │     (CCXT)       │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 📊 Core Algorithm Implementation

### 1. Trend-Score Calculation

```python
# Average of 40 trend indicators
TrendScore = (1/40) * Σ(TrendIndicator_i)  # i = 1 to 40

# Indicator types:
# - Rate of Change (10 timeframes: 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 days)
# - Simple Moving Average (10 timeframes: same as above)
# - Crossover Systems (5 pairs: 20/50, 50/100, 100/200, 20/100, 20/200)
# - Linear Regression (10 timeframes: 3-18 months)
```

### 2. Emotion-Index Calculation

```python
# Average of 12 oscillators
EmotionIndex = (1/12) * Σ(Oscillator_i)  # i = 1 to 12

# Indicator types:
# - Rescaled RSI (6 parameters: 5, 8, 11, 14, 17, 20)
# - Rescaled Candle Range (6 parameters: 3, 6, 9, 12, 15, 18)
```

### 3. Anchored-Trend-Score

```python
# Updated only when Emotion-Index changes sign
if sign(EmotionIndex_current) != sign(EmotionIndex_previous):
    AnchoredTrendScore = TrendScore_current
# Otherwise remains constant
```

### 4. Timing-Indicator

```python
TimingIndicator = AnchoredTrendScore - EmotionIndex

# Trading signals:
# TimingIndicator > 1.0  → Buy opportunity (uptrend + oversold)
# TimingIndicator < -1.0 → Sell opportunity (downtrend + overbought)
```

## 🚀 Quick Start

### Prerequisites

- **Backend**
  - Python 3.8+
  - Redis 4.0+

- **Frontend**
  - Node.js 16+
  - npm or yarn

### Installation

#### 1. Clone Repository

```bash
git clone https://github.com/yourusername/trend_emotion_timing.git
cd trend_emotion_timing
```

#### 2. Backend Setup

```bash
# Install Python dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env file with your Binance API keys and other configurations
```

#### 3. Frontend Setup

```bash
cd frontend
npm install
# or use yarn
yarn install
```

#### 4. Start Redis

```bash
# Windows (using WSL or Redis for Windows)
redis-server --port 6388

# Linux/Mac
redis-server --port 6388
```

#### 5. Launch Services

**Backend Services:**

```bash
# Windows
scripts\start_multi_timeframe.bat

# Linux/Mac
python services/real_time_data_updater.py &
python services/oi_data_updater.py &
python services/liquidation_websocket.py &
python services/fast_scanner.py &
python services/frontend_api.py
```

**Frontend Development Server:**

```bash
cd frontend
npm run dev
```

Visit `http://localhost:5173` to view the frontend interface.

## 📖 Usage Guide

### 1. Single Symbol Analysis

```python
from core.trend_emotion_framework import TrendEmotionTimingFramework

# Initialize framework
framework = TrendEmotionTimingFramework()
await framework.initialize()

# Analyze single trading pair
result = await framework.analyze_symbol(
    symbol="BTC/USDT",
    days=365,
    benchmark="ETH/USDT"
)

print(f"Trend Score: {result['trend_score']:.2f}")
print(f"Emotion Index: {result['emotion_index']:.2f}")
print(f"Anchored Trend: {result['anchored_trend']:.2f}")
print(f"Timing Indicator: {result['timing_indicator']:.2f}")
```

### 2. Portfolio Optimization

```python
# Analyze multiple trading pairs
symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]
portfolio_results = await framework.analyze_portfolio(
    symbols=symbols,
    days=180,
    benchmark="BTC/USDT"
)

# Build optimal portfolio (based on Paper Section 7)
optimal_weights = framework.optimize_portfolio(
    portfolio_results,
    risk_measure="volatility"  # or "var", "cvar"
)
```

## 📂 Project Structure

```
trend_emotion_timing/
├── assets/                      # Asset files including paper
│   └── 2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf
├── core/                        # Core analysis framework
│   ├── trend_emotion_framework.py   # Main framework class
│   ├── tet_analyzer.py              # Analyzer
│   ├── anchoring_mechanism.py       # Anchoring mechanism
│   ├── data_processor.py            # Data processing
│   ├── visualization.py             # Visualization
│   └── config.py                    # Configuration management
├── services/                    # Real-time data services
│   ├── frontend_api.py              # REST API (FastAPI)
│   ├── fast_scanner.py              # Fast signal scanner
│   ├── real_time_data_updater.py    # Real-time price updates
│   ├── oi_data_updater.py           # Open interest data
│   ├── liquidation_websocket.py     # Liquidation data
│   └── orderbook_websocket.py       # Order book data
├── analysis/                    # Backtesting and analysis tools
│   ├── tet_backtest.py              # TET strategy backtest
│   ├── signal_analyzer.py           # Signal analysis
│   └── timing_effectiveness_analyzer.py
├── frontend/                    # React frontend
│   ├── src/
│   │   ├── components/              # UI components
│   │   ├── pages/                   # Pages
│   │   └── services/                # API services
│   └── package.json
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
└── README.md                    # Documentation
```

## 🔬 Technology Stack

### Backend

| Technology | Purpose | Version |
|------------|---------|---------|
| Python | Main language | 3.8+ |
| NumPy | Numerical computing | 1.21+ |
| Pandas | Data processing | 1.3+ |
| CCXT | Exchange API | 3.0+ |
| aiohttp | Async HTTP | 3.8+ |
| Redis | Data caching | 4.2+ |
| Matplotlib | Visualization | 3.5+ |

### Frontend

| Technology | Purpose | Version |
|------------|---------|---------|
| React | UI framework | 19.1 |
| TypeScript | Type safety | 5.8 |
| Vite | Build tool | 7.1 |
| TailwindCSS | CSS framework | 3.4 |
| NextUI | UI components | 2.6 |
| Lightweight Charts | Charting | 5.0 |

## 📈 Performance & Statistical Validation

### Paper Results (S&P 500, 2015-2024)

According to the statistical data in the paper's appendix:

#### 1. Trend-Following with Time-Stop
- ❌ Most trend indicators show **negative returns** with fixed time-stops
- ✅ All strategies using counter-signal exits are **profitable**

#### 2. Emotion-Index Predictive Power
- 📉 When Emotion = -1.0: 89% probability of price increase (1 week)
- 📈 When Emotion = +1.0: 41% probability of price increase (1 week)

#### 3. Anchored-Trend-Score Improvement
- Over **60%** win rate (when Anchored-Trend = 1.0)
- Average log return positively correlated with Anchored-Trend

#### 4. Timing-Indicator Effectiveness
- Timing > 1.0: Win rate **57-63%**, average return **0.4-0.9%** (1 week)
- Timing < -1.0: Corresponding short opportunities

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

### How to Contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Dr. Oliver Reiss** - Original paper author, thank you for the groundbreaking research
- **Binance** - For providing stable data APIs
- **CCXT** - Excellent unified exchange interface
- All open-source community contributors

## 📚 References

1. Reiss, O. (2025). *Trend-Emotion-Timing*. NAAIM Founders Award 2025 Submission.
2. Markowitz, H. (1952). *Portfolio Selection*. The Journal of Finance.
3. Sharpe, W. F. (1964). *Capital Asset Prices: A Theory of Market Equilibrium*.
4. Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*.

## 📞 Contact

- **GitHub Issues**: [Submit Issue](https://github.com/yourusername/trend_emotion_timing/issues)
- **Email**: your.email@example.com

---

<p align="center">
  <strong>⚠️ Disclaimer</strong><br>
  This project is for educational and research purposes only.<br>
  Cryptocurrency trading carries high risk and may result in financial loss.<br>
  Use this software for live trading at your own risk.<br>
  Please understand the algorithms and market risks thoroughly before use.
</p>

<p align="center">
  Made with ❤️ for Quantitative Finance Research
</p>
