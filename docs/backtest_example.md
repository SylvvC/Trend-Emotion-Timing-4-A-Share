# TET交易系统回测使用示例

## 交易策略设计原理

### 核心交易规则

#### 🎯 入场信号
- **强买入 (STRONG_BUY)**: 时机指标 > 1.5，使用80%最大仓位
- **买入 (BUY)**: 时机指标 > 1.0，使用50%最大仓位
- **最低信心度**: 75%以上才考虑入场
- **仓位控制**: 最大仓位不超过总资金的80%

#### 🎯 出场信号
1. **止损**: 亏损超过8%自动止损
2. **止盈**: 盈利超过20%自动止盈
3. **信号转换**: 
   - 任何SELL/STRONG_SELL信号立即出场
   - 时机指标转负且 < -1.0 时出场
4. **风险管理**: 保留1%现金避免满仓

### 仓位管理策略

```python
仓位分配规则:
- STRONG_BUY: 80% × 最大仓位 × 信号强度调整
- BUY: 50% × 最大仓位 × 信号强度调整  
- SELL: 降至20%最大仓位
- STRONG_SELL: 清仓
- HOLD: 保持当前仓位不变
```

## 使用示例

### 1. 基础回测 - 验证策略有效性

```bash
# 测试BTC过去90天表现
python tet_backtest.py --symbol BTC/USDT --days 90 --timeframe 1h
```

**期望输出**:
- 总收益率对比买入持有策略
- 交易次数和胜率统计
- 风险指标(夏普比率、最大回撤)
- 三个图表：组合价值、信号分布、收益对比

### 2. 参数优化回测

```bash
# 测试不同止损止盈参数
python tet_backtest.py --symbol ETH/USDT --days 180 --timeframe 4h \
    --capital 50000 --max-position 0.8 --stop-loss 0.05 --take-profit 0.15

python tet_backtest.py --symbol ETH/USDT --days 180 --timeframe 4h \
    --capital 50000 --max-position 0.8 --stop-loss 0.10 --take-profit 0.25
```

**对比分析**:
- 较紧止损(5%)vs较松止损(10%)
- 较低止盈(15%)vs较高止盈(25%)
- 交易频率和总收益的权衡

### 3. 多时间框架对比

```bash
# 15分钟短期策略
python tet_backtest.py --symbol SOL/USDT --days 30 --timeframe 15m \
    --capital 10000 --max-position 0.6

# 4小时中期策略  
python tet_backtest.py --symbol SOL/USDT --days 90 --timeframe 4h \
    --capital 10000 --max-position 0.8

# 日线长期策略
python tet_backtest.py --symbol SOL/USDT --days 365 --timeframe 1d \
    --capital 10000 --max-position 1.0
```

**分析要点**:
- 短期策略: 交易频繁，需要更紧的风控
- 中期策略: 平衡收益和风险，推荐配置
- 长期策略: 交易次数少，适合趋势投资

### 4. 不同市场环境测试

```bash
# 牛市测试 (选择历史牛市时期)
python tet_backtest.py --symbol BTC/USDT --days 120 --timeframe 1h \
    --capital 100000 --save-plots

# 熊市测试 (选择历史熊市时期)  
python tet_backtest.py --symbol BTC/USDT --days 180 --timeframe 1h \
    --capital 100000 --save-plots

# 震荡市测试
python tet_backtest.py --symbol ETH/USDT --days 90 --timeframe 1h \
    --capital 100000 --save-plots
```

## 回测结果解读

### 📊 关键性能指标

1. **总收益率**: 策略总收益 vs 买入持有收益
2. **夏普比率**: 风险调整后收益，>1.0为优秀
3. **最大回撤**: 最大亏损幅度，<15%为可接受
4. **胜率**: 盈利交易占比，>50%为良好
5. **平均单笔收益**: 每次交易平均收益率

### 📈 图表分析

1. **组合价值图**: 
   - 蓝线：策略组合价值变化
   - 灰线：标的价格变化
   - 绿色三角：买入点
   - 红色倒三角：卖出点

2. **时机指标图**:
   - 紫线：时机指标值
   - 绿色阴影：买入区域(>1.0)
   - 红色阴影：卖出区域(<-1.0)
   - 彩色点：不同信号类型

3. **收益对比图**:
   - 蓝线：TET策略累计收益
   - 灰线：买入持有累计收益

### ⚠️ 回测局限性

1. **滑点成本**: 实际交易存在买卖价差
2. **手续费**: 未考虑交易手续费(通常0.1%-0.2%)
3. **流动性**: 大额交易可能影响价格
4. **过拟合风险**: 历史表现不等于未来表现

### 💡 优化建议

1. **参数调优**:
   - 根据不同币种调整止损止盈比例
   - 考虑币种波动性调整仓位大小

2. **风险控制**:
   - 设置最大日损失限额
   - 考虑相关性，避免过度集中

3. **实盘应用**:
   - 先小资金测试
   - 逐步增加仓位
   - 定期回顾调整策略

## 输出文件说明

- **backtest_result_*.json**: 详细回测数据，包含所有交易记录
- **backtest_*.png**: 回测图表(如使用--save-plots)
- **控制台输出**: 实时交易日志和最终报告

使用这个回测系统可以在实盘前充分验证TET策略的有效性，为实际交易提供数据支持。