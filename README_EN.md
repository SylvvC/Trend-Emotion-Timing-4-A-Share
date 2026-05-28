# Trend-Emotion-Timing (TET) A-Share Quantitative Trading System

[![Paper](https://img.shields.io/badge/Paper-Reiss%202025-blue)](assets/2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf)
[![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)]()
[![React](https://img.shields.io/badge/React-19.1-61DAFB)]()
[![AKShare](https://img.shields.io/badge/Data-AKShare-orange)]()
[![License](https://img.shields.io/badge/License-MIT-yellow)]()

> This project is a complete implementation and replication of Dr. Oliver Reiss's (CFTe, MFTA) academic paper "*Trend-Emotion-Timing*" published in 2025, adapted for the **Chinese A-share market**. Submitted for the NAAIM Founders Award 2025, this research introduces an innovative quantitative trading framework that addresses the core contradiction in trend-following strategies: short-term mean reversion versus medium-term momentum effects.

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
- ✅ Benchmarking (Relative Strength Analysis vs CSI 300)
- ✅ Anchoring mechanism
- ✅ Portfolio Optimization (based on Markowitz-Sharpe theory)

### 2. Deep Adaptation for Chinese A-Share Markets
- 📈 Original paper uses S&P 500 constituents (2015-2024)
- 🇨🇳 This project targets the **Chinese A-share market** (SSE + SZSE)
- 📊 Data source: AKShare (free, no API key required)
- 🕐 Multi-timeframe support: 1m, 5m, 15m, 30m, 60m, daily
- 📅 A-share trading hours auto-detection (Beijing 9:30-11:30, 13:00-15:00)

### 3. Production-Grade Real-Time System
- 📊 Real-time signal calculation and broadcasting (every 5 minutes)
- 💾 Redis signal caching (port 6388)
- 📱 Telegram / DingTalk notifications (configured via .env, no hardcoded credentials)
- 🖥️ Modern React web frontend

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
│  │  Data Updater    │  │  TET Analyzer    │                │
│  │  (AKShare)       │  │  (Core Logic)    │                │
│  └──────────────────┘  └──────────────────┘                │
└───────────────────────────────┬─────────────────────────────┘
                                │
┌───────────────────────────────┴─────────────────────────────┐
│                        Data Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │    Redis     │  │   AKShare    │  │  Historical Data │  │
│  │   (Cache)    │  │  A-Share API │  │  (Daily/Intraday)│  │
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
# - Linear Regression (10 timeframes: ~1–24 months of trading days)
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
# TimingIndicator < -1.0 → Sell/reduce opportunity (downtrend + overbought)
```

### 5. Benchmarking (Relative Strength)

```python
# Compare against benchmark index (default: CSI 300 sh000300)
RatioChart = StockPrice / BenchmarkPrice
TrendScore_Benchmark = TrendScore(RatioChart)

# Joint Trend Score
JointTrendScore = sign(T1, T2) × min(|T1|, |T2|)
# where T1 = TrendScore, T2 = TrendScore_Benchmark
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
# Edit .env (AKShare requires no API key — mainly configure Redis and notifications)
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
python services/fast_scanner.py &
python services/frontend_api.py
```

**Frontend Development Server:**

```bash
cd frontend
npm run dev
```

Visit `http://localhost:5173` to view the frontend interface.

### Configuration

Edit the `.env` file:

```bash
# Redis Configuration
REDIS_HOST=localhost
REDIS_PORT=6388
REDIS_PASSWORD=

# A-Share Analysis Parameters
DEFAULT_BENCHMARK=sh000300   # CSI 300 index
TIMEFRAME=daily              # Main timeframe (daily / 60 / 30 / 15 / 5 / 1)
LOOKBACK_DAYS=900            # ⚠️ Must be ≥ 900: trend_score requires 512+ daily candles
SCAN_INTERVAL=300            # Scan interval (seconds)

# Signal Thresholds
STRONG_BUY_THRESHOLD=1.0
STRONG_SELL_THRESHOLD=-1.0
ENTRY_MIN_TIMING=1.0         # Minimum Timing-Indicator threshold

# Notifications (leave blank to disable)
ENABLE_NOTIFICATIONS=true
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
DINGTALK_WEBHOOK=
DINGTALK_SECRET=
```

> **Note**: AKShare uses public endpoints — no API key required to fetch A-share data.

## 📖 Usage Guide

### 1. Single Stock Analysis

```python
from core.trend_emotion_framework import TrendEmotionTimingFramework

# Initialize framework
framework = TrendEmotionTimingFramework()
await framework.initialize()

# Analyze a single A-share stock (CATL as example)
result = await framework.analyze_symbol(
    symbol="300750",          # CATL (宁德时代)
    days=900,                 # 900 days needed for valid trend_score
    benchmark="sh000300"      # CSI 300 as benchmark
)

print(f"Trend Score: {result['trend_score']:.2f}")
print(f"Emotion Index: {result['emotion_index']:.2f}")
print(f"Anchored Trend: {result['anchored_trend']:.2f}")
print(f"Timing Indicator: {result['timing_indicator']:.2f}")
```

### 2. Portfolio Optimization

```python
# Analyze New Energy sector core holdings
symbols = ["300750", "002594", "300274", "601012", "600438", "002202", "600900"]
# CATL    BYD       Sungrow   LONGi     Tongwei   Goldwind  Yangtze

portfolio_results = await framework.analyze_portfolio(
    symbols=symbols,
    days=900,
    benchmark="sh000300"      # CSI 300 as benchmark
)

# Build optimal portfolio (based on Paper Section 7)
optimal_weights = framework.optimize_portfolio(
    portfolio_results,
    risk_measure="volatility"  # or "var", "cvar"
)
```

### 3. Command-Line Analysis

```bash
# Analyze a single stock (daily, 900 days — required for valid trend_score)
python core/tet_analyzer.py --symbol 300750 --days 900 --visualize

# Use intraday data (60-minute bars)
python core/tet_analyzer.py --symbol 300274 --timeframe 60 --days 30

# Custom benchmark (SSE Composite)
python core/tet_analyzer.py --symbol 300750 --benchmark sh000001 --days 900
```

### 4. Real-Time Signal Monitoring

Once the real-time scanner is running, the system will:

1. Calculate TET indicators for all New Energy sector stocks every 5 minutes
2. Identify signals meeting the threshold:
   - `Timing > 1.0` → Strong buy signal (uptrend + oversold pullback)
   - `Timing < -1.0` → Strong sell signal (downtrend + overbought bounce)
3. Send notifications via Telegram / DingTalk (configured in .env)
4. Update the frontend Dashboard in real time

## 📂 Project Structure

```
trend_emotion_timing/
├── assets/                      # Asset files including paper
│   └── 2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf
├── core/                        # Core analysis framework
│   ├── trend_emotion_framework.py   # Main framework class
│   ├── tet_analyzer.py              # Analyzer (CLI entry point)
│   ├── anchoring_mechanism.py       # Anchoring mechanism
│   ├── data_processor.py            # A-share data processing (AKShare)
│   ├── technical_indicators.py      # TET indicator calculations
│   ├── visualization.py             # Visualization
│   ├── config.py                    # Config (default 30 A-share stocks)
│   └── order_executor.py             # Order executor (stub for A-shares)
├── services/                    # Real-time data services
│   ├── frontend_api.py              # REST API (FastAPI)
│   ├── fast_scanner.py              # Fast signal scanner
│   ├── real_time_data_updater.py    # Real-time price updates
│   └── signal_dashboard.py          # Signal dashboard
├── analysis/                    # Backtesting and analysis tools
│   ├── tet_backtest.py              # TET strategy backtest
│   ├── tet_backtest_enhanced.py     # Enhanced backtest
│   ├── signal_analyzer.py           # Signal analysis
│   ├── enhanced_analyzer.py         # Enhanced analysis
│   └── timing_effectiveness_analyzer.py
├── backtest/                    # Backtest system
│   ├── test_indicators.py           # Indicator tests
│   └── visualization_patch.py       # Visualization patch
├── scripts/                     # Launch scripts
│   ├── start_multi_timeframe.bat    # Windows launcher
│   ├── start_tet_services.bat       # Start all services
│   └── stop_all_monitoring.bat      # Stop all services
├── frontend/                    # React frontend
│   ├── src/
│   │   ├── components/              # UI components
│   │   ├── pages/                   # Pages
│   │   ├── hooks/                   # React Hooks
│   │   ├── stores/                  # Zustand state management
│   │   └── services/                # API services
│   ├── package.json
│   └── vite.config.ts
├── tests/                       # Test files
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
└── README_EN.md                 # This document
```

## 🔬 Technology Stack

### Backend

| Technology | Purpose | Version |
|------------|---------|---------|
| Python | Main language | 3.8+ |
| NumPy | Numerical computing | 1.21+ |
| Pandas | Data processing | 1.3+ |
| AKShare | A-share market data (free) | 1.0+ |
| Redis | Signal data caching | 4.2+ |
| FastAPI | REST API service | 0.100+ |
| Matplotlib | Visualization | 3.5+ |
| scikit-learn | ML utilities | 1.0+ |
| scipy | Scientific computing | 1.7+ |

### Frontend

| Technology | Purpose | Version |
|------------|---------|---------|
| React | UI framework | 19.1 |
| TypeScript | Type safety | 5.8 |
| Vite | Build tool | 7.1 |
| TailwindCSS | CSS framework | 3.4 |
| NextUI | UI components | 2.6 |
| Zustand | State management | 5.0 |
| TanStack Query | Data fetching | 5.90 |
| Lightweight Charts | Charting library | 5.0 |
| Framer Motion | Animation | 12.23 |

### Data Sources

- **AKShare**: Free Python library, no API key required
  - `stock_zh_a_hist()`: A-share daily/weekly/monthly OHLCV
  - `stock_zh_a_hist_min_em()`: A-share intraday (1/5/15/30/60 min)
  - `stock_zh_index_daily()`: Index daily OHLCV
- **Default benchmark**: CSI 300 (`sh000300`)
- **Supported indices**: SSE Composite `sh000001`, CSI 300 `sh000300`, CSI 500 `sh000905`, ChiNext `sz399006`

## 📈 Performance & Statistical Validation

### Paper Results (S&P 500, 2015-2024)

According to the statistical data in the paper's appendix:

#### 1. Trend-Following with Time-Stop
- ❌ Most trend indicators show **negative returns** with fixed time-stops
- ✅ All strategies using counter-signal exits are **profitable**

#### 2. Emotion-Index Predictive Power
- 📉 When Emotion = -1.0: 89% probability of price increase (1 week)
- 📈 When Emotion = +1.0: 41% probability of price increase (1 week)
- Average log return increases as Emotion decreases

#### 3. Anchored-Trend-Score Improvement
- Over **60%** win rate (when Anchored-Trend = 1.0)
- Average log return positively correlated with Anchored-Trend

#### 4. Timing-Indicator Effectiveness
- Timing > 1.0: Win rate **57-63%**, average return **0.4-0.9%** (1 week)
- Timing < -1.0: Corresponding sell/reduce opportunities

### A-Share Backtesting

```bash
# Backtest New Energy sector (daily, 900 days)
python analysis/tet_backtest_enhanced.py --symbols 300750,002594,300274,601012 --days 900

# View statistical report
python analysis/timing_effectiveness_analyzer.py

# Scan all default A-share stocks
python services/fast_scanner.py
```

## 🎯 Use Cases

### 1. Quantitative Stock Screening
- Automatically identify buy/sell timing for A-shares
- Relative strength ranking vs CSI 300
- Multi-timeframe confirmation

### 2. Discretionary Trading Assistance
- Visualize market emotion and trend
- Identify strong stocks during overbought/oversold conditions
- Portfolio rebalancing reminders

### 3. Research and Education
- Learn quantitative finance theory
- Validate technical analysis effectiveness in A-share markets
- Paper replication and extension research

## 🔧 Advanced Features

### 1. Multi-Timeframe Analysis

```python
# Configure multiple timeframes
timeframes = ['5', '15', '60', 'daily']

for tf in timeframes:
    days = 900 if tf == 'daily' else 30
    result = await framework.analyze_symbol(
        symbol="300750",      # CATL
        timeframe=tf,
        days=days
    )
    print(f"{tf}: Timing = {result['timing_indicator']:.2f}")
```

### 2. Custom Indicator Weights

```python
# Override the default equal-weight voting
custom_weights = {
    'roc': 0.3,        # Rate of Change weight
    'sma': 0.3,        # SMA weight
    'crossover': 0.2,  # Crossover weight
    'linreg': 0.2      # Linear Regression weight
}

framework.set_indicator_weights(custom_weights)
```

### 3. Periodic Portfolio Rebalancing

```python
# Periodically check portfolio
while True:
    portfolio_scores = await framework.analyze_portfolio(symbols)

    for symbol, score in portfolio_scores.items():
        if score['timing_indicator'] < -1.5:
            print(f"Reduce position: {symbol}")
        elif score['timing_indicator'] > 1.5:
            print(f"Add position: {symbol}")

    await asyncio.sleep(3600)  # 1 hour
```

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!

### How to Contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 code style
- Add unit tests
- Update relevant documentation
- Maintain accuracy of paper algorithms

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **Dr. Oliver Reiss** - Original paper author, thank you for the groundbreaking research
- **AKShare** - For providing a free, easy-to-use A-share market data interface
- All open-source community contributors

## 📚 References

1. Reiss, O. (2025). *Trend-Emotion-Timing*. NAAIM Founders Award 2025 Submission.
2. Markowitz, H. (1952). *Portfolio Selection*. The Journal of Finance.
3. Sharpe, W. F. (1964). *Capital Asset Prices: A Theory of Market Equilibrium*.
4. Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*.

## 📞 Contact

- **GitHub Issues**: [Submit Issue](https://github.com/yourusername/trend_emotion_timing/issues)
- **Paper Discussion**: See contact details in the original paper PDF

---

<p align="center">
  <strong>⚠️ Disclaimer</strong><br>
  This project is for educational and research purposes only.<br>
  A-share stock market investment carries risk and may result in financial loss.<br>
  Use this software for live trading at your own risk.<br>
  This tool does not constitute investment advice. Please understand the algorithms and market risks thoroughly before use.
</p>

<p align="center">
  Made with ❤️ for Quantitative Finance Research
</p>
