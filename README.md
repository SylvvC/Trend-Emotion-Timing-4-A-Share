# Trend-Emotion-Timing (TET) A股量化交易系统

[![Paper](https://img.shields.io/badge/Paper-Reiss%202025-blue)](assets/2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf)
[![Python](https://img.shields.io/badge/Python-3.8%2B-brightgreen)]()
[![React](https://img.shields.io/badge/React-19.1-61DAFB)]()
[![AKShare](https://img.shields.io/badge/数据-AKShare-orange)]()
[![License](https://img.shields.io/badge/License-MIT-yellow)]()

> 本项目是对 Dr. Oliver Reiss（CFTe, MFTA）于 2025 年发表的学术论文《Trend-Emotion-Timing》的完整复现与实现，并针对**中国A股市场·新能源与电气设备板块**进行了深度适配。聚焦宁德时代、比亚迪、阳光电源、隆基绿能等新能源核心标的，覆盖动力电池、光伏、风电、储能、输配电全产业链。

[**中文**] | [English](README_EN.md)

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
- ✅ Benchmarking（相对强度分析，以沪深300为基准）
- ✅ Anchoring 机制
- ✅ Portfolio Optimization（基于 Markowitz-Sharpe 理论）

### 2. 针对中国A股市场的深度适配
- 📈 原论文使用 S&P 500 成分股（2015-2024）
- 🇨🇳 本项目适配**中国A股市场**（沪深两市）
- 📊 数据来源：AKShare（免费，无需 API 密钥）
- 🕐 支持日线/分钟级别多时间框架（1m, 5m, 15m, 30m, 60m, 日线）
- 📅 A股交易时段自动识别（北京时间 9:30-11:30，13:00-15:00）

### 3. 生产级实时系统
- 📊 实时信号计算与推送（每 5 分钟扫描全部标的）
- 💾 Redis 数据缓存（端口 6388）
- 📱 Telegram / 钉钉 通知（.env 配置，无硬编码凭证）
- 🖥️ 现代化 React 前端

## ⚡ 覆盖标的：新能源与电气设备板块（30支）

| 代码 | 名称 | 细分方向 |
|------|------|---------|
| 300750 | 宁德时代 CATL | 动力/储能电池 |
| 002594 | 比亚迪 BYD | 动力电池/新能源车 |
| 300014 | 亿纬锂能 EVE Energy | 动力/储能电池 |
| 002812 | 恩捷股份 Enjie | 锂电隔膜 |
| 002460 | 赣锋锂业 Ganfeng | 锂资源 |
| 002466 | 天齐锂业 Tianqi | 锂资源 |
| 002074 | 国轩高科 Guoxuan | 动力电池 |
| 603659 | 璞泰来 Putailai | 负极材料 |
| 300274 | 阳光电源 Sungrow | 光伏逆变器 |
| 601012 | 隆基绿能 LONGi | 硅片/组件 |
| 600438 | 通威股份 Tongwei | 多晶硅/电池片 |
| 002129 | TCL中环 TCL Zhonghuan | 硅片 |
| 605117 | 德业股份 Deye | 储能逆变器 |
| 688390 | 固德威 Goodwe | 光储逆变器 |
| 002202 | 金风科技 Goldwind | 风电整机 |
| 601615 | 明阳智能 MingYang | 风电整机 |
| 600900 | 长江电力 Yangtze Power | 水电/清洁能源 |
| 600905 | 三峡能源 CTG | 风光发电运营 |
| 600025 | 华能水电 Huaneng Hydro | 水电 |
| 600089 | 特变电工 TBEA | 输变电设备 |
| 600875 | 东方电气 Dongfang | 发电设备 |
| 601727 | 上海电气 Shanghai Electric | 发电/输变电 |
| 601877 | 正泰电器 CHINT | 低压电器 |
| 600406 | 国电南瑞 NARI | 智能电网 |
| 601669 | 中国电建 POWERCHINA | 电力建设 |
| 000400 | 许继电气 XJ Electric | 智能电网 |
| 300124 | 汇川技术 Inovance | 工业控制/变频器 |
| 300037 | 新宙邦 Capchem | 电解液 |
| 300919 | 中伟股份 CNGR | 前驱体材料 |
| 300990 | 盛弘股份 Shengong | 电力电子/储能 |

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
│  │  Data Updater    │  │  TET Analyzer    │                │
│  │  (AKShare)       │  │  (Core Logic)    │                │
│  └──────────────────┘  └──────────────────┘                │
└───────────────────────────────┬─────────────────────────────┘
                                │
┌───────────────────────────────┴─────────────────────────────┐
│                        Data Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │    Redis     │  │   AKShare    │  │  Historical Data │  │
│  │   (Cache)    │  │  A股数据源   │  │  (日线/分钟线)   │  │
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
# - Linear Regression (10 个时间框架: 约 1-24 个月的交易日)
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
# 对比基准指数（默认：沪深300 sh000300）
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
git clone https://github.com/SylvvC/trend_emotion_timing.git
cd trend_emotion_timing
```

#### 2. 后端设置

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件（AKShare 无需 API 密钥，主要配置 Redis 和通知）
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

#### 5. 启动服务（一键启动）

```bash
# 赋予执行权限（首次运行一次）
chmod +x start.sh

# 启动所有后端服务 + 前端
bash start.sh

# 仅后端（不启动 React 前端）
bash start.sh --no-frontend
```

`start.sh` 会自动：
1. 检查 Python 依赖（自动安装缺失包）
2. 验证 Redis 是否运行（未运行则提示启动命令）
3. 启动 `real_time_data_updater`（数据更新，日线/900天）
4. 启动 `fast_scanner`（信号扫描，每5分钟）
5. 启动 `frontend_api`（FastAPI，端口 8000）
6. 可选：启动 React 前端（端口 5173）
7. Ctrl+C 一键停止所有服务

服务启动后访问：
- **后端 API 文档**：http://localhost:8000/docs
- **买入信号**：http://localhost:8000/api/leaderboard/buy
- **卖出信号**：http://localhost:8000/api/leaderboard/sell
- **前端界面**：http://localhost:5173

**日志查看：**

```bash
tail -f logs/data_updater.log   # 数据更新状态
tail -f logs/fast_scanner.log   # 信号扫描结果
tail -f logs/frontend_api.log   # API 服务日志
```

### 配置说明

编辑 `.env` 文件：

```bash
# Redis 配置
REDIS_HOST=localhost
REDIS_PORT=6388
REDIS_PASSWORD=

# A股分析参数
DEFAULT_BENCHMARK=sh000300   # 沪深300指数
TIMEFRAME=daily              # 主时间框架（daily / 60 / 30 / 15 / 5 / 1）
LOOKBACK_DAYS=900            # ⚠️ 必须 ≥ 900：trend_score 需要 512+ 根日K线
SCAN_INTERVAL=300            # 扫描间隔（秒）

# 信号阈值
STRONG_BUY_THRESHOLD=1.0
STRONG_SELL_THRESHOLD=-1.0
ENTRY_MIN_TIMING=1.0         # 最小 Timing-Indicator 阈值

# 通知设置（填写后生效，留空则不发送）
ENABLE_NOTIFICATIONS=true
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here
DINGTALK_WEBHOOK=
DINGTALK_SECRET=
```

> **注意**：AKShare 使用公开接口，无需任何 API 密钥即可获取 A 股历史及实时数据。`LOOKBACK_DAYS=900` 约能拉取 593 根交易日日线，满足 trend_score 的 512 根最低要求。

## 📖 使用指南

### 1. 单支股票分析

```python
from core.trend_emotion_framework import TrendEmotionTimingFramework

# 初始化框架
framework = TrendEmotionTimingFramework()
await framework.initialize()

# 分析单支A股（以宁德时代为例）
result = await framework.analyze_symbol(
    symbol="300750",          # 宁德时代 CATL
    days=900,                 # 需要 900 天才能保证 trend_score 有效
    benchmark="sh000300"      # 沪深300为基准
)

print(f"Trend Score: {result['trend_score']:.2f}")
print(f"Emotion Index: {result['emotion_index']:.2f}")
print(f"Anchored Trend: {result['anchored_trend']:.2f}")
print(f"Timing Indicator: {result['timing_indicator']:.2f}")
```

### 2. 投资组合优化

```python
# 分析新能源板块核心标的
symbols = ["300750", "002594", "300274", "601012", "600438", "002202", "600900"]
# 宁德时代 比亚迪  阳光电源  隆基绿能  通威股份  金风科技  长江电力

portfolio_results = await framework.analyze_portfolio(
    symbols=symbols,
    days=900,
    benchmark="sh000300"      # 沪深300为基准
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

### 4. 命令行分析

```bash
# 分析单支股票（日线，900天 — 满足 trend_score 最低数据要求）
python core/tet_analyzer.py --symbol 300750 --days 900 --visualize

# 使用分钟线数据（近期行情）
python core/tet_analyzer.py --symbol 300274 --timeframe 60 --days 30

# 自定义基准指数（上证综指）
python core/tet_analyzer.py --symbol 300750 --benchmark sh000001 --days 900
```

### 5. 实时信号监控

启动实时扫描器后，系统会：

1. 每 5 分钟（可配置）计算所有新能源板块股票的 TET 指标
2. 识别满足条件的交易信号：
   - `Timing > 1.0` → 强烈买入信号（上升趋势 + 超卖回调）
   - `Timing < -1.0` → 强烈卖出信号（下跌趋势 + 超买反弹）
3. 通过 Telegram / 钉钉 发送通知（.env 配置）
4. 在前端 Dashboard 实时更新

## 📂 项目结构

```
trend_emotion_timing/
├── assets/                      # 论文等资产文件
│   └── 2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf
├── core/                        # 核心分析框架
│   ├── trend_emotion_framework.py   # 主框架类
│   ├── tet_analyzer.py              # 分析器（命令行入口）
│   ├── anchoring_mechanism.py       # 锚定机制
│   ├── data_processor.py            # A股数据处理（AKShare）
│   ├── technical_indicators.py      # TET 指标计算
│   ├── visualization.py             # 可视化
│   ├── config.py                    # 配置管理（默认30支A股）
│   └── order_executor.py             # 交易执行（A股版为存根）
├── services/                    # 实时数据服务
│   ├── frontend_api.py              # REST API (FastAPI)
│   ├── fast_scanner.py              # 快速信号扫描器
│   ├── real_time_data_updater.py    # 实时价格更新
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
| AKShare | A股市场数据（免费） | 1.0+ |
| Redis | 信号数据缓存 | 4.2+ |
| FastAPI | REST API 服务 | 0.100+ |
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

- **AKShare**：免费 Python 库，无需 API 密钥
  - `stock_zh_a_hist()`：A股日线/周线/月线 OHLCV
  - `stock_zh_a_hist_min_em()`：A股分钟线（1/5/15/30/60 分钟）
  - `stock_zh_index_daily()`：沪深指数日线数据
- **默认基准**：沪深300指数（`sh000300`）
- **支持指数**：上证综指 `sh000001`、沪深300 `sh000300`、中证500 `sh000905`、创业板 `sz399006`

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
- Timing < -1.0: 对应减仓/卖出机会

### A股市场回测

```bash
# 运行A股回测（新能源核心标的，日线，900天）
python analysis/tet_backtest_enhanced.py --symbols 300750,002594,300274,601012 --days 900

# 查看统计报告
python analysis/timing_effectiveness_analyzer.py

# 沪深300成分股全扫描
python services/fast_scanner.py
```

## 🎯 应用场景

### 1. 量化选股
- 自动识别A股买卖时机
- 相对强度排名（vs 沪深300）
- 多时间框架确认

### 2. 主观交易辅助
- 可视化市场情绪与趋势
- 发现超买/超卖中的强势股
- 投资组合再平衡提醒

### 3. 研究与教学
- 学习量化金融理论
- 验证技术分析在A股市场的有效性
- 论文复现与扩展研究

## 🔧 高级功能

### 1. 多时间框架分析

```python
# 配置多个时间框架（日线为主，分钟线辅助确认）
timeframes = ['5', '15', '60', 'daily']

for tf in timeframes:
    days = 900 if tf == 'daily' else 30
    result = await framework.analyze_symbol(
        symbol="300750",      # 宁德时代 CATL
        timeframe=tf,
        days=days
    )
    print(f"{tf}: Timing = {result['timing_indicator']:.2f}")
```

### 2. 自定义指标权重

```python
# 覆盖默认的等权重投票
custom_weights = {
    'roc': 0.3,        # Rate of Change 权重
    'sma': 0.3,        # SMA 权重
    'crossover': 0.2,  # Crossover 权重
    'linreg': 0.2      # Linear Regression 权重
}

framework.set_indicator_weights(custom_weights)
```

### 3. 定期组合再平衡

```python
# 定期检查投资组合
while True:
    portfolio_scores = await framework.analyze_portfolio(symbols)

    for symbol, score in portfolio_scores.items():
        if score['timing_indicator'] < -1.5:
            print(f"减仓信号: {symbol}")
        elif score['timing_indicator'] > 1.5:
            print(f"加仓信号: {symbol}")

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
- **AKShare** - 提供免费、易用的A股市场数据接口
- 所有开源社区的贡献者

## 📚 参考文献

1. Reiss, O. (2025). *Trend-Emotion-Timing*. NAAIM Founders Award 2025 Submission.
2. Markowitz, H. (1952). *Portfolio Selection*. The Journal of Finance.
3. Sharpe, W. F. (1964). *Capital Asset Prices: A Theory of Market Equilibrium under Conditions of Risk*.
4. Wilder, J. W. (1978). *New Concepts in Technical Trading Systems*.

---

<p align="center">
  <strong>⚠️ 免责声明</strong><br>
  本项目仅用于教育和研究目的。A股市场投资存在风险，可能导致资金损失。<br>
  使用本软件进行实盘交易的风险由使用者自行承担。<br>
  请在充分理解算法原理和市场风险后谨慎使用。本工具不构成任何投资建议。
</p>

<p align="center">
  Made with ❤️ for Quantitative Finance Research
</p>
