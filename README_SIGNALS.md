# TET实时买卖信号监控系统

基于Trend-Emotion-Timing论文框架的实时加密货币交易信号监控系统。

## 🚀 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置API密钥
编辑 `src/config.py` 文件，设置你的Binance API密钥：
```python
BN_API_KEY = "your_api_key"
BN_API_SECRET = "your_secret_key"
```

### 3. 启动Redis服务器
```bash
# Windows
redis-server.exe

# Linux/Mac
redis-server
```

### 4. 运行实时监控
```bash
# 监控主流币种 (15分钟线)
python start_monitor.py

# 监控DeFi币种 (1小时线)
python start_monitor.py --symbols defi --timeframe 1h

# 监控Layer1币种 (5分钟线，60天历史数据)
python start_monitor.py --symbols layer1 --timeframe 5m --days 60
```

## 📊 监控功能

### 实时信号类型
- 🟢 **STRONG_BUY**: 强烈买入 (时机指标 > 1.5)
- 🟢 **BUY**: 买入 (时机指标 > 1.0)
- 🟡 **HOLD**: 持有 (时机指标 -1.0 ~ 1.0)
- 🔴 **SELL**: 卖出 (时机指标 < -1.0)
- 🔴 **STRONG_SELL**: 强烈卖出 (时机指标 < -1.5)

### 显示信息
- 实时价格
- 时机指标值 (Timing Indicator)
- 信心度百分比
- 信号时间戳
- 中文解释

## 🔧 配置选项

### 币种组合
- `default`: 15个主流币种 (BTC, ETH, BNB等)
- `defi`: 10个DeFi代币 (UNI, AAVE, COMP等)  
- `layer1`: 10个Layer1项目 (ETH, SOL, AVAX等)

### 时间框架
- `5m`: 5分钟线 (适合短线交易)
- `15m`: 15分钟线 (推荐默认)
- `30m`: 30分钟线 
- `1h`: 1小时线 (适合中线交易)
- `4h`: 4小时线 (适合长线交易)

### 历史数据
- 默认30天历史数据用于指标计算
- 可调整为7-90天

## 📈 信号分析工具

### 查看投资组合报告
```bash
python signal_analyzer.py
```

### 分析特定币种
```bash
python signal_analyzer.py BTC
python signal_analyzer.py ETH
```

### 功能
- 信号统计和分布
- 简单收益率计算
- 胜率分析
- 可视化图表

## 💾 数据存储

### 自动保存
- `signal_history.json`: 历史信号记录
- `tet_signals.log`: 运行日志

### 手动备份
```bash
# 备份信号历史
cp signal_history.json signal_history_backup_$(date +%Y%m%d).json
```

## ⚠️ 重要提示

### 风险声明
- **这只是技术分析工具，不构成投资建议**
- **数字货币交易存在重大风险**
- **请谨慎使用，控制仓位**
- **建议结合其他分析方法**

### 使用建议
1. **验证期**: 先观察1-2周信号准确性
2. **小额测试**: 用少量资金验证策略
3. **分批建仓**: 不要all-in单个信号
4. **止损保护**: 设置合理止损点
5. **定期回顾**: 分析信号表现，调整策略

### 信号解读
- 强信号不等于立即行动
- 结合市场大环境判断
- 关注信号持续性
- 避免频繁交易

## 🛠️ 故障排除

### 常见问题
1. **API连接失败**: 检查网络和API密钥
2. **Redis连接错误**: 确保Redis服务运行
3. **数据不足**: 某些新币种可能数据不足
4. **信号异常**: 检查Binance API限制

### 调试模式
```bash
# 启用详细日志
export LOG_LEVEL=DEBUG
python start_monitor.py
```

## 📚 论文逻辑

### 核心原理
1. **趋势得分**: 40个技术指标的综合评分
2. **情绪指数**: 12个震荡指标测量超买超卖
3. **锚定机制**: 只在情绪变号时更新趋势评分
4. **时机指标**: Anchored_Trend - Emotion_Index

### 信号生成
- **买入条件**: 上升趋势 + 超卖状态
- **卖出条件**: 下降趋势 + 超买状态
- **阈值**: |时机指标| > 1.0 为强信号

## 🔄 更新日志

### v1.0.0 (2024-xx-xx)
- 实时信号监控
- 多币种支持
- 历史数据存储
- 信号分析工具
- 可视化图表

## 📧 支持

如有问题或建议，请查看项目文档或提交Issue。