# 增强指标测试脚本使用说明

## 📋 概述

本文件夹包含了专门用于测试增强指标（OI、清算、订单簿）输出情况的测试脚本，可以帮助你分析不同标的在各种增强指标下的计算结果。

## 🧪 测试脚本

### 1. `minimal_test.py` - 基础功能测试 (推荐首先运行)

**功能特点：**
- 纯功能测试，不依赖真实数据
- 使用模拟数据测试所有增强指标
- 快速验证指标计算逻辑是否正常

**运行方式：**
```bash
# 从项目根目录运行
python tests\minimal_test.py
```

### 2. `simple_enhanced_test.py` - 简化版完整测试

**功能特点：**
- 优先尝试获取真实数据，失败时使用模拟数据
- 测试2-3个主流标的
- 详细输出各类指标结果

**运行方式：**
```bash
# 从项目根目录运行
python tests\simple_enhanced_test.py
```

### 3. `test_enhanced_indicators_output.py` - 完整测试脚本

**功能特点：**
- 测试10个主流加密货币标的
- 详细分析OI、清算、订单簿三类指标
- 生成完整的统计报告和JSON结果文件
- 包含指标信号分布统计

**运行方式：**
```bash
# 需要修复导入问题后运行
python tests\test_enhanced_indicators_output.py
```

### 4. `run_enhanced_test.py` - 快速测试脚本

**功能特点：**
- 支持命令行参数
- 可单个或批量测试标的
- 简化输出格式，便于快速查看结果

**运行方式：**
```bash
# 单个标的详细测试
python tests\run_enhanced_test.py -s BTC/USDT

# 多个标的测试
python tests\run_enhanced_test.py -m BTC/USDT ETH/USDT SOL/USDT

# 快速测试模式（BTC, ETH, BNB）
python tests\run_enhanced_test.py -q
```

## 📊 测试的指标类型

### OI (持仓量) 指标 - 趋势类
1. **OI-价格背离信号** (24h, 72h周期)
   - 四象限分析：价格+OI变化组合判断
   - 输出：买入(+1.0)、卖出(-1.0)、观望(0.0)

2. **OI动量信号** (24h, 168h周期)
   - OI变化率 > 15%：趋势加速(+1.0)
   - OI变化率 < -15%：趋势衰竭(-1.0)

### 清算 (Liquidation) 指标 - 情绪类
1. **清算压力指数** (15min, 30min周期)
   - 多空清算失衡度判断市场情绪
   - 压力 > 30%：恐慌情绪(+1.0)
   - 压力 < -30%：贪婪情绪(-1.0)

### 订单簿 (Orderbook) 指标 - 情绪类
1. **订单流失衡信号** (5, 10, 20, 50周期)
   - 买卖成交量失衡度 > 20%：强烈情绪信号
   - 输出：看涨(+1.0)、看跌(-1.0)、中性(0.0)

2. **买卖压力比率** (3, 5, 10, 15周期)
   - 买卖挂单深度失衡度 > 50%：压力信号
   - 输出：买方压力(+1.0)、卖方压力(-1.0)、平衡(0.0)

## 📈 输出示例

### 单个标的测试输出示例：
```
🎯 单个标的详细测试: BTC/USDT
==========================================

📊 BTC/USDT 测试结果:
数据概览:
  OHLCV数据: 720条
  OI数据: 162条
  清算数据: 28笔
  订单簿数据: ✅可用

🔶 OI指标分析:
  oi_divergence_24h: 最新值=0.000, 信号数=15
  oi_momentum_24h: 最新值=0.000, 信号数=8
  OI统计: 当前=229950317, 平均=235000000

⚡ 清算指标分析:
  liquidation_pressure_15min: 最新值=0.000, 信号数=3
  清算统计: 多头=15000, 空头=8500

📈 订单簿指标分析:
  order_flow_imbalance_10: 最新值=1.000, 信号数=45
  bid_ask_pressure_5: 最新值=0.000, 信号数=22
  订单流统计: 买量=850, 卖量=720
  失衡率: 0.083

🎯 整体增强指标:
  增强趋势分数: 0.125
  增强情绪指数: 0.089
  时机指标: 0.036
  信号解释: 🟡 中性
```

## 🗂️ 结果文件

测试完成后会生成以下文件：
- `enhanced_indicators_test_YYYYMMDD_HHMMSS.json` - 完整测试结果
- `quick_enhanced_test.json` - 快速测试结果

**JSON文件结构：**
```json
{
  "test_info": {
    "timestamp": "测试时间",
    "symbols_tested": ["测试的标的列表"],
    "successful_tests": 8,
    "failed_tests": 2
  },
  "symbol_results": {
    "BTC/USDT": {
      "data_summary": {...},
      "oi_analysis": {...},
      "liquidation_analysis": {...},
      "orderbook_analysis": {...},
      "overall_indicators": {...}
    }
  },
  "summary": {
    "data_availability": {...},
    "indicator_statistics": {...}
  }
}
```

## ⚠️ 注意事项

1. **数据依赖**：需要Redis中有相关增强数据
2. **数据服务**：确保以下服务正在运行：
   - `services/oi_data_updater.py` (OI数据)
   - `services/liquidation_websocket.py` (清算数据)
   - `services/orderbook_websocket.py` (订单簿数据)

3. **数据不足处理**：
   - 如果某种数据不可用，相关指标会输出0或空值
   - 测试脚本会标注数据可用性状态

4. **计算逻辑参考**：
   - 指标计算逻辑：`@core\technical_indicators.py`
   - 数据获取逻辑：`@services\fast_scanner.py`

## 🚀 快速开始

1. **基础功能测试**（推荐先运行）：
```bash
# 从项目根目录运行，测试指标计算逻辑
python tests\minimal_test.py
```

2. **带数据的完整测试**（需要Redis和数据服务）：
```bash
# 确保Redis运行并且有增强数据
redis-cli ping
redis-cli -n 0 keys "open_interest:*" | head -3

# 运行简化版测试
python tests\simple_enhanced_test.py
```

3. **查看结果并分析不同标的的指标表现差异**

## 🔍 故障排除

**常见问题：**

1. **"数据获取失败"** - 检查Redis连接和数据服务状态
2. **"指标计算失败"** - 检查数据格式和长度是否匹配
3. **"某某数据不可用"** - 对应的数据采集服务未运行

**调试模式：**
```bash
# 启用详细日志
export PYTHONPATH=/path/to/project
python -c "
import logging
logging.basicConfig(level=logging.DEBUG)
" && python run_enhanced_test.py -s BTC/USDT
```

这些测试脚本可以帮助你深入了解增强指标在不同市场条件和标的上的表现，为进一步优化策略提供数据支持。