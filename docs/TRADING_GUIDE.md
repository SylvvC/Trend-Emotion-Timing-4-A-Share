# TET框架交易指南

## 概述

本指南详细介绍TET (Trend-Emotion-Timing) 框架的交易功能和配置方法，包括标准交易和马丁格尔策略的使用。

## 核心交易模块

### 1. FuturesTrader 合约交易器

`src/futures_trader.py` 是核心交易执行模块，负责：
- 自动执行买卖信号
- 持仓管理和风险控制
- 马丁格尔策略实现
- 钉钉通知集成

### 2. FastScanner 快速扫描器

`fast_scanner.py` 是实时信号扫描和交易执行器，负责：
- 多符号实时信号扫描
- 交易参数配置
- 连接TET分析和交易执行

## 功能特性

- ✅ **智能开仓**: 信号触发时自动开多仓
- ✅ **挂单优化**: 优先使用限价单减少手续费
- ✅ **风险控制**: 自动止损止盈
- ✅ **钉钉通知**: 开仓/平仓实时推送
- ✅ **容错处理**: 完善的异常处理机制
- ✨ **可配置风控**: 自定义持仓数量、止损止盈比例
- ✨ **测试交易模式**: 安全的单次开仓测试功能
- 🔥 **马丁格尔策略**: 递增式加仓策略支持

## 交易参数配置

### 基础交易参数

```bash
python fast_scanner.py \
  --symbols BTC/USDT,ETH/USDT \
  --timeframe 15m \
  --leverage 20 \
  --position-size 100 \
  --max-positions 5 \
  --stop-loss 3.0 \
  --take-profit 6.0
```

#### 核心参数说明
- `--symbols`: 交易符号，逗号分隔 (如: BTC/USDT,ETH/USDT)
- `--timeframe`: 时间框架 (1m, 5m, 15m, 1h, 4h, 1d)
- `--leverage`: 杠杆倍数 (默认: 20)
- `--position-size`: 单次开仓金额，USDT (默认: 100)
- `--max-positions`: 最大同时持仓数量 (默认: 3)
- `--stop-loss`: 止损百分比 (默认: 3.0%)
- `--take-profit`: 止盈百分比 (默认: 6.0%)

### 风险管理参数
- `--test-trading`: 启用测试交易模式，执行一次测试开仓后退出
- `--interval`: 扫描间隔秒数 (默认: 60秒)

### 开仓触发条件
同时满足以下条件才会自动开仓：
1. **信号类型**: STRONG_BUY 或 BUY
2. **信号强度**: timing_indicator > 1.0
3. **价格验证**: 信号价格与市价偏差 < 5%
4. **持仓限制**: 未超过最大持仓数

## 马丁格尔策略

### 马丁格尔策略原理

马丁格尔策略是一种递增式加仓策略：
1. 初始开仓：基准仓位大小
2. 价格回调时加仓：仓位大小按倍率递增
3. 重新计算止盈止损：基于平均成本价格
4. 最多支持3层加仓 (总共4次开仓)

### 马丁格尔参数配置

```bash
python fast_scanner.py \
  --symbols BTC/USDT \
  --timeframe 15m \
  --position-size 100 \
  --enable-martingale \
  --martingale-levels 3 \
  --martingale-multiplier 2.0
```

#### 马丁参数详解
- `--enable-martingale`: 启用马丁格尔策略开关
- `--martingale-levels`: 最大加仓层数 (默认: 3层，总共4次开仓)
- `--martingale-multiplier`: 加仓倍率 (默认: 2.0倍)

### 马丁格尔仓位大小计算

**示例配置**: 基础仓位100 USDT，倍率2.0

| 层级 | 仓位大小 (USDT) | 计算公式 |
|------|----------------|----------|
| 第1层 (初始) | 100 | base_size |
| 第2层 | 200 | 100 × 2.0^1 |
| 第3层 | 400 | 100 × 2.0^2 |
| 第4层 | 800 | 100 × 2.0^3 |

**总投入**: 1500 USDT (100+200+400+800)

### 马丁格尔止盈止损重计算

每次加仓后，系统会重新计算：

1. **平均成本价**：所有开仓价格按仓位加权平均
2. **新止损价**：平均成本价 × (1 ± 止损百分比)
3. **新止盈价**：平均成本价 × (1 ± 止盈百分比)

**示例**：
- 第1层：BTC 50000 USDT买入 100 USDT
- 第2层：BTC 48000 USDT买入 200 USDT
- 平均成本：(50000×100 + 48000×200) ÷ 300 = 48667 USDT
- 新止损：48667 × 0.97 = 47207 USDT (3%止损)
- 新止盈：48667 × 1.06 = 51587 USDT (6%止盈)

## 完整配置示例

### 标准交易配置
```bash
# 保守配置 - 小仓位，低杠杆
python fast_scanner.py \
  --symbols BTC/USDT,ETH/USDT,BNB/USDT \
  --timeframe 1h \
  --leverage 10 \
  --position-size 50 \
  --max-positions 3 \
  --stop-loss 2.0 \
  --take-profit 4.0 \
  --interval 300

# 激进配置 - 大仓位，高杠杆
python fast_scanner.py \
  --symbols BTC/USDT,ETH/USDT \
  --timeframe 15m \
  --leverage 25 \
  --position-size 200 \
  --max-positions 2 \
  --stop-loss 4.0 \
  --take-profit 8.0
```

### 马丁格尔交易配置
```bash
# 保守马丁配置
python fast_scanner.py \
  --symbols BTC/USDT \
  --timeframe 1h \
  --position-size 50 \
  --leverage 15 \
  --enable-martingale \
  --martingale-levels 2 \
  --martingale-multiplier 1.5 \
  --stop-loss 5.0 \
  --take-profit 10.0

# 激进马丁配置
python fast_scanner.py \
  --symbols BTC/USDT,ETH/USDT \
  --timeframe 15m \
  --position-size 100 \
  --leverage 20 \
  --enable-martingale \
  --martingale-levels 3 \
  --martingale-multiplier 2.0 \
  --stop-loss 3.0 \
  --take-profit 6.0
```

### 🚀 快速启动

#### 1. 仅信号监控（推荐新手）
```bash
python fast_scanner.py
```

#### 2. 启用自动交易（使用config.py配置）
```bash
python fast_scanner.py --enable-trading
```

#### 3. 手动指定API密钥
```bash
python fast_scanner.py --enable-trading \
  --api-key "your_api_key" \
  --api-secret "your_api_secret"
```

#### 4. 自定义风控参数
```bash
python fast_scanner.py --enable-trading \
  --max-positions 3 \
  --stop-loss 2.5 \
  --take-profit 10.0
```

## 参数说明

### 基础参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|----- |
| `--enable-trading` | 启用自动交易 | False | `--enable-trading` |
| `--test-trading` | 启用测试交易模式 | False | `--test-trading` |
| `--api-key` | 交易所API密钥 | None | `--api-key "your_key"` |
| `--api-secret` | 交易所API密文 | None | `--api-secret "your_secret"` |
| `--interval` | 扫描间隔(秒) | 60 | `--interval 30` |

### 风控参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|----- |
| `--max-positions` | 最大同时持仓数量 | 3 | `--max-positions 5` |
| `--stop-loss` | 止损百分比 | 3.0% | `--stop-loss 2.5` |
| `--take-profit` | 止盈百分比 | 6.0% | `--take-profit 10.0` |

### 马丁格尔参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|----- |
| `--enable-martingale` | 启用马丁格尔策略 | False | `--enable-martingale` |
| `--martingale-levels` | 马丁最大层数 | 3 | `--martingale-levels 2` |
| `--martingale-multiplier` | 马丁递增倍率 | 2.0 | `--martingale-multiplier 1.5` |

### 通知参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|----- |
| `--dingtalk-webhook` | 钉钉机器人URL | 已配置 | `--dingtalk-webhook "your_url"` |
| `--dingtalk-secret` | 钉钉机器人密钥 | 已配置 | `--dingtalk-secret "your_secret"` |

## 数据存储

### Redis 数据结构

**持仓数据存储**
```
Key: tet:positions:{timeframe}
数据格式: JSON
{
  "BTC/USDT": {
    "symbol": "BTC/USDT",
    "side": "long",
    "size": 0.005,
    "entry_price": 50000.0,
    "leverage": 20,
    "is_martingale": true,
    "martingale_level": 2,
    "martingale_history": [
      {
        "level": 1,
        "size": 0.002,
        "price": 52000.0,
        "time": "2024-01-01T10:00:00",
        "order_id": "123456"
      },
      {
        "level": 2,
        "size": 0.004,
        "price": 50000.0,
        "time": "2024-01-01T11:00:00",
        "order_id": "123457"
      }
    ],
    "stop_loss_price": 47207.0,
    "take_profit_price": 51587.0
  }
}
```

## 风险管理

### 马丁格尔风险控制

1. **最大层数限制**：防止无限加仓
2. **倍率控制**：避免单次加仓过大
3. **失败处理**：单层加仓失败时放弃该次加仓，不影响整体策略
4. **资金管理**：确保账户余额足够支撑最大可能投入

### 建议配置组合

| 风险等级 | 基础仓位 | 杠杆 | 马丁层数 | 倍率 | 最大投入 |
|----------|----------|------|----------|------|----------|
| 保守 | 50 USDT | 10x | 2层 | 1.5x | 175 USDT |
| 平衡 | 100 USDT | 15x | 3层 | 2.0x | 1500 USDT |
| 激进 | 200 USDT | 25x | 3层 | 2.5x | 4050 USDT |

### ⚠️ 安全须知
1. **首次使用请务必使用测试网**
2. **仔细检查API密钥权限**（仅需要合约交易权限）
3. **从小资金开始测试**
4. **定期检查持仓状态**

### API 配置要求
- 需要开通合约交易权限
- 建议限制API的IP白名单
- 不要给API提现权限
- 定期更换API密钥

## 监控和通知

### 钉钉通知集成

交易器支持钉钉实时通知：
- 开仓通知
- 平仓通知
- 马丁加仓通知
- 错误预警

配置方法请参考 `src/config.py` 中的钉钉配置。

### 实时监控

```bash
# 启动信号监控面板
python signal_dashboard.py

# 启动完整监控服务 (Windows)
start_tet_services.bat
```

## 交易日志

系统会记录以下文件：
- `tet_signals.log`: 完整的信号和交易日志
- Redis数据库: 持仓状态和信号历史
- `tet_analyzer.log`: 分析日志

## 安全注意事项

1. **测试环境**: 首次使用建议在测试网环境验证
2. **资金管理**: 合理控制单次投入和总投入比例
3. **止损设置**: 务必设置合理的止损参数
4. **网络监控**: 确保网络稳定，避免执行延迟
5. **API安全**: 妥善保管API密钥，设置合理权限

## 常见问题

### Q: 马丁格尔策略什么时候会加仓？
A: 当已有持仓的同一符号再次出现强买入信号，且当前层数未达到最大限制时会自动加仓。

### Q: 如何确认马丁格尔是否正常工作？
A: 查看钉钉通知或日志，会显示"马丁加仓成功"的消息，包含层级和仓位信息。

### Q: 加仓失败怎么办？
A: 系统会记录失败日志并放弃该次加仓，不会影响现有持仓和后续策略执行。

### Q: 如何停止马丁格尔策略？
A: 移除 `--enable-martingale` 参数重启扫描器，现有马丁持仓会继续按原止盈止损执行。

### Q: 为什么不执行交易？
A: 检查以下项目：
1. 是否启用了 `--enable-trading`
2. API密钥是否正确配置
3. 是否满足交易触发条件
4. 账户余额是否充足
5. 网络连接是否正常

### Q: 如何停止自动交易？
A: 按 `Ctrl+C` 停止程序，程序会自动保存当前持仓状态

### Q: 如何查看当前持仓？
A: 查看Redis数据库中的持仓数据或程序启动时的日志输出

### Q: 能否只卖出不买入？
A: 当前版本仅支持做多策略，不支持做空

### Q: 测试交易模式是什么？
A: 使用 `--test-trading` 启用测试模式，该模式会：
- 只执行一次开仓操作
- 使用较低的开仓条件便于测试
- 适合验证交易功能是否正常

---

## 技术支持

如遇问题请查看：
- 日志文件：`tet_analyzer.log`, `tet_signals.log`
- Redis数据：检查持仓和信号存储
- 网络连接：确认Binance API连接正常

## 支持的交易所

当前版本支持：
- Binance 合约交易
- 可扩展支持其他交易所

## 免责声明

本系统仅供学习和研究使用，使用者需要自行承担交易风险。建议：
1. 充分了解合约交易风险
2. 使用闲置资金进行交易
3. 定期监控系统运行状态
4. 根据市场变化调整参数