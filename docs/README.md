# Trend-Emotion-Timing (TET) Framework for Cryptocurrency Analysis

这是基于Dr. Oliver Reiss论文《Trend – Emotion – Timing》的完整实现，专门适配虚拟货币市场分析。该框架解决了传统趋势跟踪策略在市场情绪极端时点的时机问题。

## 核心特性

### 🎯 核心理念
- **趋势-情绪分离**: 只在市场情绪中性时评估趋势，避免情绪化判断
- **锚定机制**: 情绪指数变号时才更新趋势判断，提高信号稳定性
- **时机指标**: 结合趋势强度和情绪状态，精确识别最佳买卖时机

### 📊 指标体系
- **40个趋势指标**: ROC、SMA、交叉系统、线性回归等多维度趋势分析
- **12个情绪指标**: RSI、蜡烛范围等震荡指标测量市场情绪
- **基准比较**: 支持与BTC等基准币种的相对强度分析

### 🚀 技术特点
- **异步架构**: 高效的数据获取和并发分析
- **Redis缓存**: 智能缓存机制，避免重复计算
- **实时分析**: 支持多时间框架的实时市场分析
- **可视化**: 丰富的图表展示，包括趋势-情绪散点图

## 安装和配置

### 1. 环境要求
- Python 3.8+
- Redis服务器
- Binance API密钥（用于数据获取）

### 2. 安装依赖
```bash
pip install -r requirements.txt
```

### 3. 配置
在 `src/config.py` 中配置：
- Binance API密钥和密码
- Redis连接信息
- 代理设置（如需要）

## 脚本说明和使用方法

### 📁 脚本分类

#### 🎯 核心分析脚本
1. **`src/tet_analyzer.py`** - 主要分析脚本（最完整）
2. **`enhanced_analyzer.py`** - 增强版分析器（多时间框架）
3. **`signal_analyzer.py`** - 历史信号回测分析
4. **`tet_backtest.py`** - TET交易系统回测（新增）⭐
5. **`tet_backtest_enhanced.py`** - 增强版动态风险管理回测（推荐）⭐

#### 🔄 实时监控脚本  
6. **`start_monitor.py`** - 实时信号监控启动器
7. **`real_time_signals.py`** - 实时信号监控核心

#### 🧪 测试和调试脚本
8. **`test_framework.py`** - 框架测试
9. **`quick_test.py`** - 快速测试
10. **`test_numerical_stability.py`** - 数值稳定性测试

### 🚀 使用方法

#### 1. 核心TET分析（推荐）
```bash
# 单币种深度分析
python src/tet_analyzer.py --symbol BTC/USDT --days 365 --visualize

# 基准对比分析
python src/tet_analyzer.py --symbol ETH/USDT --benchmark BTC/USDT --days 180 --visualize

# 投资组合分析
python src/tet_analyzer.py --portfolio --symbols BTC/USDT,ETH/USDT,BNB/USDT --days 90 --visualize

# 使用默认币种组合
python src/tet_analyzer.py --portfolio --default-symbols --days 60 --save-plots
```

#### 2. 多时间框架增强分析
```bash
# 单个币种多时间框架分析
python enhanced_analyzer.py --symbol BTC/USDT --days 180

# 多币种快速扫描
python enhanced_analyzer.py --symbols BTC/USDT,ETH/USDT,SOL/USDT --timeframes 1h,4h,1d --days 90
```

#### 3. 实时信号监控
```bash
# 启动主流币种监控（推荐新手）
python start_monitor.py --symbols default --timeframe 15m --days 30 --interval 30

# 启用钉钉告警监控 - STRONG_BUY/SELL信号预警
python start_monitor.py --symbols default --timeframe 15m --days 30 --interval 30 \
    --dingtalk-webhook "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN" \
    --dingtalk-secret "YOUR_SECRET"

# DeFi币种监控 + 钉钉告警
python start_monitor.py --symbols defi --timeframe 1h --days 60 --interval 60 \
    --dingtalk-webhook "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN"

# Layer1公链监控
python start_monitor.py --symbols layer1 --timeframe 4h --days 90 --interval 120

# 直接运行监控核心（高级用户）
python real_time_signals.py
```

#### 4. 历史信号回测
```bash
# 分析历史信号表现
python signal_analyzer.py

# 注意：需要先运行实时监控生成 signal_history.json 文件
```

#### 5. TET交易系统回测（新功能）⭐
```bash
# 基础回测 - BTC 90天
python tet_backtest.py --symbol BTC/USDT --days 90 --timeframe 1h

# 详细回测配置
python tet_backtest.py --symbol ETH/USDT --days 180 --timeframe 4h \
    --capital 50000 --max-position 0.8 --stop-loss 0.08 --take-profit 0.20 \
    --save-plots --verbose

# 短期策略回测
python tet_backtest.py --symbol SOL/USDT --days 30 --timeframe 15m \
    --capital 10000 --max-position 0.6

# 长期策略回测  
python tet_backtest.py --symbol BTC/USDT --days 365 --timeframe 1d \
    --capital 100000 --save-plots
```

#### 6. 增强版动态风险管理回测（推荐）⭐
```bash
# 基础增强版回测 - 使用2倍ATR止损 + SAR跟踪止盈
python tet_backtest_enhanced.py --symbol BTC/USDT --days 90 --timeframe 1h

# 自定义风险参数
python tet_backtest_enhanced.py --symbol ETH/USDT --days 180 --timeframe 4h \
    --capital 50000 --max-position 0.8 --atr-multiplier 2.5 --profit-threshold 0.15 \
    --save-plots --verbose

# 保守策略 - 1.5倍ATR止损，15%利润阈值
python tet_backtest_enhanced.py --symbol BTC/USDT --days 120 --timeframe 1h \
    --capital 100000 --atr-multiplier 1.5 --profit-threshold 0.15

# 激进策略 - 2.5倍ATR止损，25%利润阈值
python tet_backtest_enhanced.py --symbol SOL/USDT --days 60 --timeframe 30m \
    --capital 20000 --atr-multiplier 2.5 --profit-threshold 0.25 --save-plots
```

#### 7. 测试和验证
```bash
# 快速功能测试
python quick_test.py

# 数值稳定性测试
python test_numerical_stability.py

# 完整框架测试
python test_framework.py
```

### 🛠️ 参数说明

#### 通用参数
- `--symbol`: 单个币种分析（如 BTC/USDT）
- `--symbols`: 多币种列表，逗号分隔
- `--days`: 历史数据天数（默认365）
- `--benchmark`: 基准币种（默认BTC/USDT）
- `--visualize`: 显示图表
- `--save-plots`: 保存图表到文件
- `--verbose`: 详细日志模式

#### 监控专用参数
- `--timeframe`: K线时间框架（5m, 15m, 30m, 1h, 4h）
- `--interval`: 扫描间隔（秒）
- `--symbols`: 币种组合（default, defi, layer1）
- `--dingtalk-webhook`: 钉钉机器人Webhook URL
- `--dingtalk-secret`: 钉钉机器人Secret密钥（可选，用于加签验证）

#### 增强分析参数
- `--timeframes`: 多时间框架，逗号分隔（1h,4h,1d）
- `--portfolio`: 投资组合模式
- `--default-symbols`: 使用预设币种列表

#### 回测专用参数
- `--capital`: 初始资金（默认10000）
- `--max-position`: 最大仓位比例（默认0.8）
- `--stop-loss`: 止损比例（默认0.08）
- `--take-profit`: 止盈比例（默认0.20）
- `--save-plots`: 保存回测图表

#### 增强版回测参数
- `--atr-multiplier`: ATR止损倍数（默认2.0）
- `--profit-threshold`: 利润阈值，超过此值全部获利了结（默认0.20）
- 其他参数同基础回测

### 📋 使用顺序建议

#### 🔰 首次使用（推荐顺序）：
1. **配置检查**: 确保 `src/config.py` 中API设置正确
2. **快速测试**: `python quick_test.py` 验证环境
3. **单币种分析**: `python src/tet_analyzer.py --symbol BTC/USDT --days 30 --visualize` 了解框架
4. **回测验证**: `python tet_backtest_enhanced.py --symbol BTC/USDT --days 90` 验证增强策略
5. **启动监控**: `python start_monitor.py --symbols default --interval 60` 收集数据
6. **历史分析**: `python signal_analyzer.py` 评估表现

#### 📈 日常使用工作流：
1. **晨间扫描**: `python enhanced_analyzer.py --symbols BTC/USDT,ETH/USDT --timeframes 4h,1d`
2. **策略回测**: `python tet_backtest_enhanced.py --symbol ETH/USDT --days 30` 验证近期表现
3. **实时监控**: `python start_monitor.py` 后台运行
4. **定期回顾**: `python signal_analyzer.py` 每周分析

#### 🎛️ 高级定制：
1. 修改 `signal_config.py` 中的币种配置
2. 调整 `src/config.py` 中的阈值参数  
3. 使用 `test_framework.py` 验证修改效果

### 💡 实用提示

#### 钉钉告警配置：
- 参考 `dingtalk_setup_guide.md` 详细配置指南
- 仅对STRONG_BUY/STRONG_SELL信号发送告警
- 支持加签验证，提高安全性
- 内置60秒防刷屏机制

#### 图表输出控制：
- 添加 `--visualize` 显示交互式图表
- 添加 `--save-plots` 保存图表为PNG文件
- 移除图表显示：编辑对应脚本中的 `plt.show()` 行

#### 性能优化：
- 使用 `--days 30` 进行快速测试
- 投资组合分析建议 `--days 90` 平衡速度与准确性  
- 长期分析使用 `--days 365` 获得最佳效果

#### 数据管理：
- `signal_history.json` - 监控生成的信号历史
- `tet_analyzer.log` - 详细运行日志
- `*.png` - 保存的图表文件（如使用 --save-plots）

## 输出解释

### 信号类型
- **STRONG_BUY**: 时机指标 > 1.0（上升趋势+超卖）
- **STRONG_SELL**: 时机指标 < -1.0（下降趋势+超买）
- **BUY/SELL**: 较弱的买入/卖出信号
- **NEUTRAL**: 无明确方向信号

### 关键指标
- **Anchored Trend Score**: 锚定趋势得分 [-1, 1]
- **Emotion Index**: 情绪指数 [-1, 1]，正值表示超买，负值表示超卖
- **Timing Indicator**: 时机指标 [-2, 2]，绝对值>1.0为强信号

### 图表说明
1. **趋势-情绪散点图**: 核心图表，展示所有历史数据点在趋势-情绪平面的分布
2. **时间序列图**: 显示各指标随时间的变化趋势
3. **投资组合概览**: 多币种当前位置和信号分布

## 信号曲线图使用（Redis/CSV）

- 前置准备:
  - 运行扫描服务以写入历史信号到 Redis（已集成 recorder）。
    - Windows: `scripts\start_tet_services.bat` 或 `python services\fast_scanner.py --once`
    - Linux/macOS: `bash scripts/start_tet_services.sh` 或 `python services/fast_scanner.py --once`
  - 配置 Redis URL（可在 `.env` 中设置 `SIGNAL_DB`），默认 `redis://localhost:6388/2`。

- 绘制 Redis 历史信号曲线:
  - 命令: `python analysis/signal_curve_plotter.py --symbol BTC/USDT --timeframe 15m --backend redis --limit 500 --out backtest/plots/signal_curve.png`
  - 说明: 从 `tet:signal_history:{timeframe}:{symbol}` 读取最近 N 条记录，绘制价格、Anchored Trend、Emotion、Timing，并标注 BUY/SELL。

- 使用 CSV 作为后端（文件备份或离线分析）:
  - 命令: `python analysis/signal_curve_plotter.py --symbol BTC/USDT --timeframe 15m --backend csv --base-dir assets/data --out backtest/plots/signal_curve.png`
  - 说明: 读取 `assets/data/signals/{timeframe}/{symbol}.csv`（由 FileBackend 生成）。

- 参数说明:
  - `--symbol`: 交易对，如 `BTC/USDT`
  - `--timeframe`: 时间框架，如 `15m`、`1h`
  - `--backend`: `redis` 或 `csv`
  - `--redis-url`: Redis 连接（默认读取环境变量 `SIGNAL_DB`）
  - `--base-dir`: CSV 基础目录，默认 `assets/data`
  - `--limit`: 读取的记录条数上限（仅 `redis`）
  - `--out`: 输出图片路径；省略则弹出窗口显示

- Redis 键位约定:
  - 历史信号: `tet:signal_history:{timeframe}:{symbol}`（JSON zset，含 `timestamp`, `current_price`, `anchored_trend`, `emotion_index`, `timing_indicator`, `signal_type` 等字段）
  - 扫描摘要: `tet:scan_history:{timeframe}`（用于统计与研究）


## 📂 完整项目结构

```
TrendEmotionTiming/
├── 🎯 核心模块 (src/)
│   ├── tet_analyzer.py          # 主分析脚本（最完整）⭐
│   ├── trend_emotion_framework.py  # TET核心框架
│   ├── technical_indicators.py     # 40个趋势+12个情绪指标
│   ├── anchoring_mechanism.py      # 锚定机制算法
│   ├── data_processor.py           # 币安数据获取
│   ├── visualization.py            # 图表可视化
│   ├── config.py                   # 配置管理
│   └── main.py                     # 备用入口
│
├── 🔄 实时监控
│   ├── start_monitor.py         # 监控启动器⭐
│   ├── real_time_signals.py     # 实时信号核心
│   └── signal_config.py         # 币种配置
│
├── 📊 分析工具
│   ├── enhanced_analyzer.py     # 多时间框架分析⭐
│   ├── signal_analyzer.py       # 历史回测分析
│   ├── tet_backtest.py          # TET交易系统回测⭐
│   └── tet_backtest_enhanced.py # 增强版动态风险管理回测⭐
│
├── 🧪 测试验证
│   ├── test_framework.py        # 框架测试
│   ├── quick_test.py            # 快速测试
│   └── test_numerical_stability.py  # 数值稳定性
│
├── 📋 配置文件
│   ├── requirements.txt         # 依赖包
│   ├── README.md               # 项目文档
│   └── signal_history.json     # 信号历史（运行时生成）
│
└── 📄 参考资料
    ├── assets/pseudocode.txt    # 算法伪代码
    └── 2025_00F_Trend-Emotion-Timing-Dr.-Oliver-Reiss-CFTe-MFTA.pdf
```

### 🏃‍♂️ 快速开始指南

#### 新手推荐路径：
1. **单币种分析**: `python src/tet_analyzer.py --symbol BTC/USDT --days 180 --visualize`
2. **实时监控**: `python start_monitor.py --symbols default --timeframe 15m`
3. **历史回测**: `python signal_analyzer.py`（需先运行监控）

#### 高级用户路径：
1. **多时间框架**: `python enhanced_analyzer.py --symbols BTC/USDT,ETH/USDT --timeframes 1h,4h,1d`
2. **投资组合**: `python src/tet_analyzer.py --portfolio --default-symbols --days 365`
3. **自定义监控**: 修改 `signal_config.py` 后运行监控

### 🔧 脚本依赖关系

```
核心框架层:
src/technical_indicators.py ← 40+12个指标计算
src/anchoring_mechanism.py  ← 锚定机制
src/data_processor.py       ← 数据获取
            ↓
src/trend_emotion_framework.py ← 框架集成
            ↓
应用层:
src/tet_analyzer.py         ← 主分析程序
enhanced_analyzer.py        ← 增强分析
real_time_signals.py        ← 实时监控
signal_analyzer.py          ← 历史分析
```

## 理论基础

### 市场矛盾
- **短期（<1个月）**: 价格表现均值回归特征
- **中期（1个月-1.5年）**: 价格表现动量效应特征

### 解决方案
传统趋势跟踪策略往往在情绪极端时点产生信号，本框架通过锚定机制避免这一问题：
1. 持续监测市场情绪状态
2. 仅在情绪从极端回归中性时更新趋势判断
3. 结合趋势强度和情绪状态生成时机信号

### 数学公式
- **时机指标**: `Timing = Anchored_Trend - Emotion_Index`
- **锚定条件**: `sign(Emotion[t]) ≠ sign(Emotion[t-1])`
- **联合趋势**: `Joint_Trend = sign(Stock_Trend, Ratio_Trend) × min(|Stock_Trend|, |Ratio_Trend|)`

## 应用场景

### 1. 量化交易
- 系统化的买卖信号生成
- 多币种投资组合优化
- 风险管理和仓位控制

### 2. 投资研究
- 加密货币市场结构分析
- 趋势和情绪的相互关系研究
- 不同时间框架的市场行为对比

### 3. 风险管理
- 识别市场极端情绪状态
- 评估趋势持续性
- 时机选择优化

## 注意事项

1. **数据质量**: 确保网络连接稳定，API密钥有效
2. **计算资源**: 大规模投资组合分析需要足够的内存和计算资源
3. **市场风险**: 本框架为研究和分析工具，不构成投资建议
4. **参数调优**: 可根据具体需求调整指标参数和阈值

## 许可证

本项目仅供学习和研究使用。商业使用请联系作者获得授权。

## 贡献

欢迎提交Issue和Pull Request改进项目。

## 联系

如有问题或建议，请通过Issue联系。
