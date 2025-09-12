# TET信号回测验证系统

这是一个完整的TET(Trend-Emotion-Timing)信号回测验证系统，用于验证择时信号在历史数据中的表现。

## 功能特点

- **历史数据管理**: 自动拉取和缓存历史K线数据
- **信号回测**: 基于TET框架计算历史信号点
- **表现分析**: 分析信号后多个时间点的收益率和最大回撤
- **可视化报告**: 生成详细的控制台报告和图表

## 核心模块

### 1. historical_data_manager.py
历史数据管理器，负责：
- 从交易所API拉取历史K线数据
- Redis缓存管理（24小时过期）
- 批量数据获取和验证

### 2. signal_backtester.py  
信号回测引擎，负责：
- 计算TET技术指标（trend_score, emotion_index, timing_indicator）
- 识别满足开仓条件的历史信号点
- 信号间隔过滤（避免过度频繁）

### 3. performance_analyzer.py
表现分析器，负责：
- 计算信号后各时间点收益率（5m, 15m, 30m, 1h, 2h）
- 分析最大回撤
- 计算稳定度评分（基于信号一致性）

### 4. report_generator.py
报告生成器，负责：
- 控制台详细报告输出
- 生成可视化图表（表现概览、币种对比、时间分析）
- 保存到plots/目录

### 5. backtest_signals.py
主启动脚本，协调所有模块完成完整的回测流程。

## 使用方法

### 基本用法
```bash
# 默认参数：昨天开始回看30天，15m时间框架，主流币种
python backtest_signals.py

# 自定义参数
python backtest_signals.py --lookback -1 --timeframe 15m --days 30

# 从5天前开始回看45天，使用30m时间框架，DeFi币种
python backtest_signals.py --lookback -5 --timeframe 30m --days 45 --symbols defi

# Layer1币种，1h时间框架
python backtest_signals.py --symbols layer1 --timeframe 1h --days 60
```

### 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--lookback` | -1 | 回看起点偏移天数（-1=昨天开始，-5=5天前开始） |
| `--timeframe` | 15m | K线时间框架（5m/15m/30m/1h/4h） |
| `--days` | 30 | 历史数据回看天数 |
| `--symbols` | default | 币种组合（default/defi/layer1） |
| `--batch-size` | 10 | 批处理大小 |
| `--clear-cache` | False | 清理Redis缓存后重新拉取 |

### 币种组合

- **default**: 50+主流币种（BTC、ETH、BNB等）
- **defi**: DeFi相关币种（UNI、AAVE、COMP等）
- **layer1**: Layer1区块链币种（ETH、SOL、AVAX等）

## 开仓条件

系统使用以下条件识别有效的交易信号：
- **置信度**: ≥75%
- **时机指标**: >1.52

只有同时满足这两个条件的信号才会被纳入回测分析。

## 输出内容

### 控制台报告
详细的表格形式报告，包括：
- 基本统计信息
- 各时间段收益率和胜率
- 稳定度分析
- 详细币种表现

### 可视化图表（保存到plots/目录）
1. **performance_overview.png**: 整体表现概览
2. **symbol_comparison.png**: 币种表现对比
3. **time_analysis.png**: 时间维度分析

### 日志文件
- **backtest_signals.log**: 详细的运行日志

## 评估指标

### 收益率指标
计算信号后以下时间点的价格变化：
- 5分钟后
- 15分钟后  
- 30分钟后
- 1小时后
- 2小时后

### 风险指标
- **最大回撤**: 信号后2小时内相对信号价格的最大下跌幅度
- **胜率**: 正收益率信号的比例

### 稳定度评分
基于以下因素的综合评分（0-10分）：
- 信号一致性（主导信号类型占比）
- 信号强度（平均timing指标强度）
- 信号频率（适度的信号数量）

## 技术要求

### 依赖项
- Python 3.7+
- pandas, numpy
- matplotlib, seaborn  
- redis
- ccxt
- aiohttp
- colorama

### 基础设施
- Redis服务器（用于数据缓存）
- 稳定的网络连接（访问Binance API）

## 使用建议

1. **首次使用**: 建议先用少量币种测试
2. **缓存管理**: 首次运行会较慢，后续运行会使用缓存加速
3. **结果解读**: 重点关注稳定度评分≥7的币种
4. **风险提示**: 历史表现不代表未来收益，实际交易需考虑滑点和手续费

## 故障排除

### 常见问题
1. **Redis连接失败**: 确保Redis服务正在运行
2. **API请求失败**: 检查网络连接和代理设置
3. **内存不足**: 减少batch-size参数
4. **图表显示问题**: 确保安装了matplotlib和中文字体

### 日志分析
查看backtest_signals.log文件获取详细的错误信息和运行状态。