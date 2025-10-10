# 技术指标回测系统

## 概述

这个回测系统**直接从交易所API拉取历史数据**，基于 TET (Trend-Emotion-Timing) 指标进行回测，并输出详细的 JSON 格式日志，方便分析和优化策略。

## 主要特性

1. **从交易所API直接拉取数据**：使用 `CryptoDataProcessor` 从币安API获取历史K线数据，无需依赖Redis
2. **可配置数据时长**：支持自定义拉取天数（默认30天，建议30-90天）
3. **JSON 格式日志**：所有交易信号、成交记录和指标都保存为 JSON 格式，便于后续分析
4. **完整的回测指标**：包括胜率、收益率、夏普比率、最大回撤等关键指标
5. **批量回测**：支持单个标的或批量测试多个标的
6. **可调参数**：可自定义买入/卖出阈值、时间周期、数据天数等参数

## 使用方法

### 1. 单个标的回测

```bash
# 回测 BTC/USDT，拉取30天数据（默认参数）
python backtest/test_indicators.py --symbol BTC/USDT --days 30

# 拉取60天数据，更充足的样本
python backtest/test_indicators.py --symbol BTC/USDT --days 60

# 拉取90天数据，使用更严格的阈值
python backtest/test_indicators.py --symbol BTC/USDT --days 90 --buy-threshold 0.9 --sell-threshold -0.9
```

### 2. 批量回测多个标的

```bash
# 回测多个指定标的，每个拉取30天数据
python backtest/test_indicators.py --symbols "BTC/USDT,ETH/USDT,BNB/USDT" --days 30

# 批量回测默认标的列表（前10个），拉取60天数据
python backtest/test_indicators.py --batch --days 60
```

### 3. 不同时间周期回测

```bash
# 使用30分钟K线，拉取30天数据
python backtest/test_indicators.py --symbol BTC/USDT --timeframe 30m --days 30

# 使用1小时K线，拉取60天数据
python backtest/test_indicators.py --symbol BTC/USDT --timeframe 1h --days 60

# 使用4小时K线，拉取90天数据
python backtest/test_indicators.py --symbol BTC/USDT --timeframe 4h --days 90
```

### 4. 参数调优

```bash
# 测试不同阈值组合
python backtest/test_indicators.py --symbol BTC/USDT --days 60 --buy-threshold 0.7 --sell-threshold -0.7
python backtest/test_indicators.py --symbol BTC/USDT --days 60 --buy-threshold 0.8 --sell-threshold -0.8
python backtest/test_indicators.py --symbol BTC/USDT --days 60 --buy-threshold 0.9 --sell-threshold -0.9
```

## 输出文件

回测结果会自动保存到以下目录：
- **JSON日志**: `backtest/results/` - 存放所有回测数据和交易记录
- **可视化图表**: `backtest/plots/` - 存放分析图表（PNG格式）

### 单个标的回测

生成文件：
- `backtest/results/backtest_BTC_USDT_20250110_143025.json` - 详细回测数据
- `backtest/plots/backtest_BTC_USDT_20250110_143025.png` - 可视化分析图表

```json
{
  "backtest_info": {
    "timestamp": "2025-01-10T14:30:25",
    "total_signals": 45,
    "total_trades": 22
  },
  "metrics": {
    "symbol": "BTC/USDT",
    "timeframe": "15m",
    "buy_threshold": 0.8,
    "sell_threshold": -0.8,
    "total_trades": 22,
    "winning_trades": 13,
    "losing_trades": 9,
    "win_rate": 59.09,
    "total_pnl_percent": 15.67,
    "avg_pnl_percent": 0.71,
    "max_win": 5.23,
    "max_loss": -3.45,
    "sharpe_ratio": 1.25,
    "max_drawdown": 8.32,
    "avg_holding_hours": 3.5
  },
  "trades": [
    {
      "entry_time": "2025-01-05T10:15:00",
      "exit_time": "2025-01-05T14:30:00",
      "direction": "LONG",
      "entry_price": 42500.0,
      "exit_price": 43200.0,
      "pnl": 700.0,
      "pnl_percent": 1.65,
      "holding_bars": 17
    }
  ],
  "signals": [
    {
      "timestamp": "2025-01-05T10:15:00",
      "signal_type": "BUY",
      "timing_score": 0.85,
      "trend_score": 1.2,
      "emotion_index": 0.35,
      "price": 42500.0
    }
  ]
}
```

### 批量回测汇总

生成文件：
- `backtest/results/backtest_summary_20250110_143025.json` - 批量回测汇总数据

```json
{
  "backtest_info": {
    "timestamp": "2025-01-10T14:30:25",
    "total_signals": 450,
    "total_trades": 220
  },
  "metrics": {
    "total_symbols": 10,
    "total_trades": 220,
    "avg_win_rate": 56.8,
    "total_pnl_percent": 125.4,
    "avg_sharpe_ratio": 1.15,
    "best_symbol": "ETH/USDT",
    "worst_symbol": "DOGE/USDT",
    "symbols_results": [
      {
        "symbol": "BTC/USDT",
        "trades": 22,
        "win_rate": 59.09,
        "pnl": 15.67,
        "sharpe": 1.25
      }
    ]
  }
}
```

## 回测指标说明

| 指标 | 说明 |
|------|------|
| **total_trades** | 总交易次数 |
| **winning_trades** | 盈利交易次数 |
| **losing_trades** | 亏损交易次数 |
| **win_rate** | 胜率（%） |
| **total_pnl_percent** | 累计收益率（%） |
| **avg_pnl_percent** | 平均每笔收益率（%） |
| **max_win** | 最大单笔盈利（%） |
| **max_loss** | 最大单笔亏损（%） |
| **sharpe_ratio** | 夏普比率（风险调整后收益） |
| **max_drawdown** | 最大回撤（%） |
| **avg_holding_hours** | 平均持仓时长（小时） |

## 策略逻辑

### 信号生成

- **买入信号**：Timing Score 向上突破买入阈值（默认 0.8）
- **卖出信号**：Timing Score 向下突破卖出阈值（默认 -0.8）

### Timing Score 计算

```
Timing Score = Trend Score - Emotion Index
```

- **Trend Score**：趋势得分（40个线性回归指标的综合）
- **Emotion Index**：情绪指数（12个震荡指标的综合）

### 交易规则

1. **多头交易**：买入信号开仓 → 卖出信号平仓
2. **空头交易**：卖出信号开仓 → 买入信号平仓
3. **反向切换**：持有多头时收到卖出信号，先平多再开空（反之亦然）

## 优化策略建议

### 1. 根据 JSON 日志分析

```python
import json

# 加载回测日志
with open('backtest_BTC_USDT_20250110_143025.json', 'r') as f:
    data = json.load(f)

# 分析亏损交易
losing_trades = [t for t in data['trades'] if t['pnl'] < 0]

# 找出亏损原因
for trade in losing_trades:
    print(f"亏损交易：{trade['entry_time']} -> {trade['exit_time']}")
    print(f"持仓时长：{trade['holding_bars']} bars")
    print(f"亏损幅度：{trade['pnl_percent']:.2f}%")
```

### 2. 参数优化

根据回测结果调整参数：

```bash
# 测试不同的阈值组合
python backtest/test_indicators.py --symbol BTC/USDT --buy-threshold 0.6 --sell-threshold -0.6
python backtest/test_indicators.py --symbol BTC/USDT --buy-threshold 0.7 --sell-threshold -0.7
python backtest/test_indicators.py --symbol BTC/USDT --buy-threshold 0.9 --sell-threshold -0.9
```

### 3. 关键优化方向

根据 JSON 日志中的指标，可以从以下方面优化：

- **调整阈值**：如果交易次数过多但胜率低，提高阈值
- **时间过滤**：分析 `holding_bars`，过滤持仓时间过短的交易
- **止损止盈**：根据 `max_win` 和 `max_loss` 设置合理的止损止盈点
- **市场筛选**：通过 `timing_score_stats` 判断市场状态，在合适的市场环境交易

## 依赖环境

- Python 3.8+
- 币安API访问权限（需配置代理，见 `core/config.py`）
- 依赖包：pandas, numpy, ccxt, aiohttp, asyncio

## 命令行参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `--symbol` | str | - | 单个标的回测（如 BTC/USDT） |
| `--symbols` | str | - | 多个标的回测（逗号分隔） |
| `--batch` | flag | - | 批量回测默认标的列表 |
| `--days` | int | 30 | 拉取的历史数据天数 |
| `--timeframe` | str | 15m | K线周期（15m/30m/1h/4h/1d） |
| `--buy-threshold` | float | 0.8 | 买入信号阈值 |
| `--sell-threshold` | float | -0.8 | 卖出信号阈值 |

## 常见问题

**Q: 数据拉取失败怎么办？**

A:
1. 检查代理设置（`core/config.py` 中的 HTTP_PROXY）
2. 检查币安API是否可访问
3. 减少拉取天数（如从90天改为30天）
4. 检查网络连接

**Q: 如何查看更详细的日志？**

A: 所有信号和交易都记录在 JSON 文件中，可以用任何 JSON 查看器或编写脚本分析。

**Q: 拉取数据很慢怎么办？**

A:
1. 币安API有速率限制，需要等待
2. 批量回测时会自动添加延迟避免限流
3. 考虑使用较短的时间周期（如30天而非90天）
4. 单个标的回测比批量回测更快

**Q: 回测结果不准确？**

A:
1. 确认数据时间范围是否足够（建议至少30天）
2. 检查参数设置是否合理
3. 考虑滑点和手续费的影响（当前回测未包含）
4. 不同时间周期（15m vs 1h）结果会有差异

**Q: 推荐的数据天数是多少？**

A:
- **最小**: 30天（至少产生15-30笔交易）
- **推荐**: 60天（更稳定的统计结果）
- **理想**: 90天（覆盖完整的市场周期）
- **长期**: 180天+（需要更长时间拉取）

## 可视化图表说明

每次单个标的回测会自动生成一个包含5个子图的可视化分析报告：

1. **价格走势 + 交易信号** - 显示价格K线、买入/卖出信号点、以及盈亏交易区间
2. **Timing Score** - 显示Timing Score曲线和买卖阈值，以及信号触发区域
3. **Trend Score** - 显示趋势得分的多空强度
4. **Emotion Index** - 显示情绪指数的超买超卖状态
5. **资金曲线** - 显示累计收益曲线和关键统计指标

图表以高分辨率（300 DPI）PNG格式保存，适合用于报告和分析。

## 下一步计划

- [ ] 添加手续费和滑点模拟
- [ ] 支持多时间周期组合回测
- [x] 可视化回测结果（equity curve、信号分布图）
- [ ] 参数优化器（网格搜索最佳参数）
