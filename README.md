# Trend-Emotion-Timing (TET) 趋势-情绪-时机交易系统

[![Paper](https://img.shields.io/badge/Paper-Reiss%202025-blue)](assets/2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf)
[![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)]()
[![React](https://img.shields.io/badge/React-19.1-61DAFB)]()
[![License](https://img.shields.io/badge/License-MIT-yellow)]()

> 本项目是对 Dr. Oliver Reiss（CFTe, MFTA）于 2025 年发表的学术论文《Trend-Emotion-Timing》的完整复现与实现。该研究提交于 NAAIM Founders Award 2025，提出了一套创新的量化交易框架，用于解决趋势跟踪策略中的核心矛盾：短期均值回归与中期动量效应。

## 📖 论文核心思想

论文完整阐述了市场行为的两个关键特征：

### 市场行为的矛盾性
- **短期（1个月内）**：价格倾向于均值回归（Mean Reversion）
- **中期（1个月-2年）**：价格呈现动量效应（Momentum Effect）

### 核心问题
传统趋势跟踪策略的信号往往在超买或超卖状态下触发，导致：
- 买入信号出现在价格高点（超买）
- 卖出信号出现在价格低点（超卖）
- 短期均值回归抵消了中长期趋势优势

### 解决方案
论文提出了四个创新指标：

1. **Trend-Score（趋势评分）**
   - 基于 40 个趋势跟踪指标的投票系统
   - 包含 4 类指标，每类 10 个不同时间框架
   - 范围：-1.0（强下跌趋势）到 +1.0（强上涨趋势）

2. **Emotion-Index（情绪指数）**
   - 基于 12 个技术振荡器
   - 衡量短期超买/超卖状态
   - 范围：-1.0（超卖）到 +1.0（超买）

3. **Anchored-Trend-Score（锚定趋势评分）**
   - 在情绪中性时刻（Emotion-Index ≈ 0）评估趋势
   - 避免情绪化决策
   - 解决趋势信号的顺周期问题

4. **Timing-Indicator（时机指标）**
   - 公式：`Anchored-Trend-Score - Emotion-Index`
   - 识别"上升趋势中的回调"或"下跌趋势中的反弹"
   - |Timing-Indicator| > 1.0 表示良好的交易时机

## 🌟 项目特色

### 1. 完整的论文复现
- ✅ 实现所有 40 个趋势指标（RoC, SMA, Crossover, Linear Regression）
- ✅ 实现所有 12 个情绪指标（RSI, Candle Range）
- ✅ Benchmarking（相对强度分析）
- ✅ Anchoring 机制
- ✅ Portfolio Optimization（基于 Markowitz-Sharpe 理论）

### 2. 从股票市场到加密货币市场的适配
- 📈 原论文使用 S&P 500 成分股（2015-2024）
- 🪙 本项目适配加密货币市场（Binance）
- ⚡ 实时数据流处理
- 🔄 多时间框架分析（1m, 5m, 15m, 1h, 4h, 1d）

### 3. 生产级实时系统
- 🌐 实时 WebSocket 数据流
- 📊 实时信号计算与推送
- 💾 Redis 数据缓存
- 🎯 Discord/Telegram 通知
- 📱 现代化 Web 前端

## 🏗️ 系统架构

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

## 📊 核心算法实现

### 1. Trend-Score 计算

```python
# 40 个趋势指标的平均值
TrendScore = (1/40) * Σ(TrendIndicator_i)  # i = 1 to 40

# 指标类型：
# - Rate of Change (10 个时间框架: 24, 32, 48, 64, 96, 128, 192, 256, 384, 512 天)
# - Simple Moving Average (10 个时间框架: 同上)
# - Crossover Systems (5 组: 20/50, 50/100, 100/200, 20/100, 20/200)
# - Linear Regression (10 个时间框架: 3-18 个月)
```

### 2. Emotion-Index 计算

```python
# 12 个振荡器的平均值
EmotionIndex = (1/12) * Σ(Oscillator_i)  # i = 1 to 12

# 指标类型：
# - Rescaled RSI (6 个参数: 5, 8, 11, 14, 17, 20)
# - Rescaled Candle Range (6 个参数: 3, 6, 9, 12, 15, 18)
```

### 3. Anchored-Trend-Score

```python
# 仅在 Emotion-Index 变号时更新
if sign(EmotionIndex_current) != sign(EmotionIndex_previous):
    AnchoredTrendScore = TrendScore_current
# 否则保持不变
```

### 4. Timing-Indicator

```python
TimingIndicator = AnchoredTrendScore - EmotionIndex

# 交易信号：
# TimingIndicator > 1.0  → 买入机会（上升趋势 + 超卖）
# TimingIndicator < -1.0 → 卖出机会（下跌趋势 + 超买）
```

### 5. Benchmarking（相对强度）

```python
# 对比基准（如 BTC）
RatioChart = StockPrice / BenchmarkPrice
TrendScore_Benchmark = TrendScore(RatioChart)

# 联合趋势评分
JointTrendScore = sign(T1, T2) × min(|T1|, |T2|)
# 其中 T1 = TrendScore, T2 = TrendScore_Benchmark
```

## 🚀 快速开始

### 环境要求

- **后端**
  - Python 3.8+
  - Redis 4.0+

- **前端**
  - Node.js 16+
  - npm 或 yarn

### 安装步骤

#### 1. 克隆仓库

```bash
git clone https://github.com/yourusername/trend_emotion_timing.git
cd trend_emotion_timing
```

#### 2. 后端设置

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件，填入你的 Binance API 密钥等配置
```

#### 3. 前端设置

```bash
cd frontend
npm install
# 或使用 yarn
yarn install
```

#### 4. 启动 Redis

```bash
# Windows (使用 WSL 或 Redis for Windows)
redis-server --port 6388

# Linux/Mac
redis-server --port 6388
```

#### 5. 启动服务

**后端服务（使用提供的批处理脚本）：**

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

**前端开发服务器：**

```bash
cd frontend
npm run dev
```

访问 `http://localhost:5173` 查看前端界面。

### 配置说明

编辑 `.env` 文件：

```bash
# Binance API 配置
BN_API_KEY=your_api_key_here
BN_API_SECRET=your_api_secret_here

# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6388
REDIS_PASSWORD=

# 监控参数
TIMEFRAME=15m           # 主时间框架
LOOKBACK_DAYS=30        # 历史数据天数
SCAN_INTERVAL=30        # 扫描间隔（秒）

# 信号阈值
STRONG_BUY_THRESHOLD=1.0
STRONG_SELL_THRESHOLD=-1.0
ENTRY_MIN_TIMING=1.0    # 最小 Timing-Indicator 阈值

# 通知设置
ENABLE_NOTIFICATIONS=true
DISCORD_WEBHOOK_URL=your_webhook_url_here
```

## 📖 使用指南

### 1. 单个交易对分析

```python
from core.trend_emotion_framework import TrendEmotionTimingFramework

# 初始化框架
framework = TrendEmotionTimingFramework()
await framework.initialize()

# 分析单个交易对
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

### 2. 投资组合优化

```python
# 分析多个交易对
symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]
portfolio_results = await framework.analyze_portfolio(
    symbols=symbols,
    days=180,
    benchmark="BTC/USDT"
)

# 构建最优投资组合（基于论文第7章）
optimal_weights = framework.optimize_portfolio(
    portfolio_results,
    risk_measure="volatility"  # 或 "var", "cvar"
)
```

### 3. Trend-Emotion-Timing 图表

```python
from core.visualization import TETVisualizer

visualizer = TETVisualizer()

# 创建 TET 图表（论文图3）
visualizer.plot_tet_chart(
    portfolio_results,
    highlight_opportunities=True  # 高亮 |Timing| > 1.0 的机会
)
```

### 4. 实时信号监控

启动实时扫描器后，系统会：

1. 每 30 秒计算所有交易对的 TET 指标
2. 识别满足条件的交易信号：
   - `Timing > 1.0` → 买入信号
   - `Timing < -1.0` → 卖出信号
3. 通过 Discord/Telegram 发送通知
4. 在前端 Dashboard 实时更新

## 📂 项目结构

```
trend_emotion_timing/
├── assets/                      # 论文等资产文件
│   └── 2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf
├── core/                        # 核心分析框架
│   ├── trend_emotion_framework.py   # 主框架类
│   ├── tet_analyzer.py              # 分析器
│   ├── anchoring_mechanism.py       # 锚定机制
│   ├── data_processor.py            # 数据处理
│   ├── visualization.py             # 可视化
│   ├── config.py                    # 配置管理
│   └── futures_trader.py            # 期货交易（可选）
├── services/                    # 实时数据服务
│   ├── frontend_api.py              # REST API (FastAPI)
│   ├── fast_scanner.py              # 快速信号扫描器
│   ├── real_time_data_updater.py    # 实时价格更新
│   ├── oi_data_updater.py           # 持仓量数据更新
│   ├── liquidation_websocket.py     # 清算数据监听
│   ├── orderbook_websocket.py       # 订单簿数据
│   └── signal_dashboard.py          # 信号仪表板
├── analysis/                    # 回测与分析工具
│   ├── tet_backtest.py              # TET 策略回测
│   ├── tet_backtest_enhanced.py     # 增强回测
│   ├── signal_analyzer.py           # 信号分析
│   ├── enhanced_analyzer.py         # 增强分析
│   └── timing_effectiveness_analyzer.py  # 时机有效性分析
├── backtest/                    # 回测系统
│   ├── test_indicators.py           # 指标测试
│   └── visualization_patch.py       # 可视化补丁
├── scripts/                     # 启动脚本
│   ├── start_multi_timeframe.bat    # Windows 启动脚本
│   ├── start_tet_services.bat       # 启动所有服务
│   └── stop_all_monitoring.bat      # 停止所有服务
├── frontend/                    # React 前端
│   ├── src/
│   │   ├── components/              # UI 组件
│   │   ├── pages/                   # 页面
│   │   ├── hooks/                   # React Hooks
│   │   ├── stores/                  # Zustand 状态管理
│   │   └── services/                # API 服务
│   ├── package.json
│   └── vite.config.ts
├── tests/                       # 测试文件
├── requirements.txt             # Python 依赖
├── .env.example                 # 环境变量模板
└── README.md                    # 本文档
```

## 🔬 技术栈详解

### 后端技术

| 技术 | 用途 | 版本 |
|------|------|------|
| Python | 主要编程语言 | 3.8+ |
| NumPy | 数值计算 | 1.21+ |
| Pandas | 数据处理 | 1.3+ |
| CCXT | 交易所 API | 3.0+ |
| aiohttp | 异步 HTTP | 3.8+ |
| Redis | 数据缓存 | 4.2+ |
| Matplotlib | 数据可视化 | 3.5+ |
| scikit-learn | 机器学习工具 | 1.0+ |
| scipy | 科学计算 | 1.7+ |

### 前端技术

| 技术 | 用途 | 版本 |
|------|------|------|
| React | UI 框架 | 19.1 |
| TypeScript | 类型安全 | 5.8 |
| Vite | 构建工具 | 7.1 |
| TailwindCSS | CSS 框架 | 3.4 |
| NextUI | UI 组件库 | 2.6 |
| Zustand | 状态管理 | 5.0 |
| TanStack Query | 数据获取 | 5.90 |
| Lightweight Charts | 图表库 | 5.0 |
| Framer Motion | 动画库 | 12.23 |

### 数据源

- **Binance WebSocket**: 实时价格、订单簿、清算数据
- **Binance REST API**: 历史数据、持仓量
- **CCXT**: 标准化的交易所 API 访问

## 📈 性能与统计验证

### 论文中的统计结果（S&P 500，2015-2024）

根据论文附录的统计数据：

#### 1. Trend-Following 与时间停损
- ❌ 大多数趋势指标在固定时间停损下表现**负收益**
- ✅ 使用反向信号退出的策略**全部盈利**

#### 2. Emotion-Index 的预测能力
- 📉 Emotion = -1.0 时，1周后上涨概率：89%
- 📈 Emotion = +1.0 时，1周后上涨概率：41%
- 平均对数收益率随 Emotion 降低而增加

#### 3. Anchored-Trend-Score 的改进
- 超过 **60%** 的胜率（当 Anchored-Trend = 1.0）
- 平均对数收益率与 Anchored-Trend 呈**正相关**

#### 4. Timing-Indicator 的有效性
- Timing > 1.0: 胜率 **57-63%**，平均收益 **0.4-0.9%**（1周）
- Timing < -1.0: 对应卖空机会

### 本项目的加密货币市场验证

```bash
# 运行回测
python analysis/tet_backtest_enhanced.py --symbols BTC/USDT,ETH/USDT --days 365

# 查看统计报告
python analysis/timing_effectiveness_analyzer.py
```

## 🎯 应用场景

### 1. 量化交易
- 自动识别买卖时机
- 多时间框架确认
- 风险管理与仓位控制

### 2. 主观交易辅助
- 可视化市场情绪与趋势
- 发现超买/超卖中的趋势股
- 投资组合再平衡提醒

### 3. 研究与教学
- 学习量化金融理论
- 验证技术分析有效性
- 论文复现与扩展研究

## 🔧 高级功能

### 1. 多时间框架分析

```python
# 配置多个时间框架
timeframes = ['5m', '15m', '1h', '4h', '1d']

for tf in timeframes:
    result = await framework.analyze_symbol(
        symbol="BTC/USDT",
        timeframe=tf,
        days=30
    )
    print(f"{tf}: Timing = {result['timing_indicator']:.2f}")
```

### 2. 自定义指标权重

```python
# 覆盖默认的等权重投票
custom_weights = {
    'roc': 0.3,      # Rate of Change 权重
    'sma': 0.3,      # SMA 权重
    'crossover': 0.2,  # Crossover 权重
    'linreg': 0.2    # Linear Regression 权重
}

framework.set_indicator_weights(custom_weights)
```

### 3. 实时 Portfolio Rebalancing

```python
# 每小时检查投资组合
while True:
    portfolio_scores = await framework.analyze_portfolio(symbols)

    # 识别需要调整的仓位
    for symbol, score in portfolio_scores.items():
        if score['timing_indicator'] < -1.5:
            print(f"减仓 {symbol}")
        elif score['timing_indicator'] > 1.5:
            print(f"加仓 {symbol}")

    await asyncio.sleep(3600)  # 1小时
```

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出改进建议！

### 贡献流程

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 开发建议

- 遵循 PEP 8 代码风格
- 添加单元测试
- 更新相关文档
- 保持论文算法的准确性

## 📝 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🙏 致谢

- **Dr. Oliver Reiss** - 原始论文作者，感谢其开创性的研究工作
- **Binance** - 提供稳定的数据 API
- **CCXT** - 优秀的交易所统一接口
- 所有开源社区的贡献者

## 📚 参考文献

1. Reiss, O. (2025). *Trend-Emotion-Timing*. NAAIM Founders Award 2025 Submission.
2. Markowitz, H. (1952). *Portfolio Selection*. The Journal of Finance.
3. Sharpe, W. F. (1964). *Capital Asset Prices: A Theory of Market Equilibrium under Conditions of Risk*.
4. Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*.

## 📞 联系方式

- **GitHub Issues**: [提交问题](https://github.com/yourusername/trend_emotion_timing/issues)
- **论文讨论**: 参见原论文 PDF 中的联系方式
- **Email**: your.email@example.com

---

<p align="center">
  <strong>⚠️ 免责声明</strong><br>
  本项目仅用于教育和研究目的。加密货币交易存在高风险，可能导致资金损失。<br>
  使用本软件进行实盘交易的风险由使用者自行承担。<br>
  请在充分理解算法原理和市场风险后谨慎使用。
</p>

<p align="center">
  Made with ❤️ for Quantitative Finance Research
</p>
