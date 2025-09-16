# TET 自动合约交易功能指南

## 🎯 功能概述

fast_scanner现已集成完整的自动化合约交易功能：

- ✅ **智能开仓**: 信号触发时自动开多仓
- ✅ **挂单优化**: 优先使用限价单减少手续费
- ✅ **风险控制**: 自动止损(3%)止盈(8%)
- ✅ **钉钉通知**: 开仓/平仓实时推送
- ✅ **容错处理**: 完善的异常处理机制
- ✨ **NEW: 可配置风控**: 自定义持仓数量、止损止盈比例
- ✨ **NEW: 测试交易模式**: 安全的单次开仓测试功能

## 核心特性

### 交易参数
- **杠杆倍数**: 20倍
- **仓位大小**: 100 USDT
- **实际保证金**: 5 USDT (100÷20)
- **交易方向**: 仅做多 (Long Only)
- **执行方式**: 限价单优先，市价单兜底

### 开仓触发条件
同时满足以下条件才会自动开仓：
1. **信号类型**: STRONG_BUY 或 BUY
2. **信号强度**: timing_indicator > 1.0
3. **价格验证**: 信号价格与市价偏差 < 5%
4. **持仓限制**: 未超过最大持仓数(5个)

### 智能风控（现可配置）
- **自动止损**: 价格下跌3%自动平仓（可配置）
- **自动止盈**: 价格上涨8%自动平仓（可配置）
- **持仓上限**: 最多同时5个仓位（可配置）
- **价格保护**: 偏差过大拒绝开仓
- **重复保护**: 同币种不重复开仓

## 🚀 快速启动

### 1. 仅信号监控（推荐新手）
```bash
python fast_scanner.py
```

### 2. 启用自动交易（使用config.py配置）
```bash
python fast_scanner.py --enable-trading
```

### 3. 手动指定API密钥
```bash
python fast_scanner.py --enable-trading \
  --api-key "your_api_key" \
  --api-secret "your_api_secret"
```

### 4. 使用示例脚本（推荐）
```bash
python trading_example.py
```

### 5. 自定义扫描间隔
```bash
python fast_scanner.py --enable-trading --interval 30
```

### 6. 自定义风控参数
```bash
python fast_scanner.py --enable-trading \
  --max-positions 3 \
  --stop-loss 2.5 \
  --take-profit 10.0
```

## 参数说明

### 基础参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--enable-trading` | 启用自动交易 | False | `--enable-trading` |
| `--test-trading` | 启用测试交易模式 | False | `--test-trading` |
| `--api-key` | 交易所API密钥 | None | `--api-key "your_key"` |
| `--api-secret` | 交易所API密文 | None | `--api-secret "your_secret"` |
| `--interval` | 扫描间隔(秒) | 60 | `--interval 30` |

### 风控参数（NEW✨）
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--max-positions` | 最大同时持仓数量 | 5 | `--max-positions 3` |
| `--stop-loss` | 止损百分比 | 3.0% | `--stop-loss 2.5` |
| `--take-profit` | 止盈百分比 | 8.0% | `--take-profit 10.0` |

### 通知参数
| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--dingtalk-webhook` | 钉钉机器人URL | 已配置 | `--dingtalk-webhook "your_url"` |
| `--dingtalk-secret` | 钉钉机器人密钥 | 已配置 | `--dingtalk-secret "your_secret"` |
| `--telegram-token` | Telegram机器人Token | 已配置 | `--telegram-token "your_token"` |
| `--telegram-chat-id` | Telegram聊天ID | 已配置 | `--telegram-chat-id "your_id"` |

## 安全须知

### ⚠️ 重要提醒
1. **首次使用请务必使用测试网**
2. **仔细检查API密钥权限**（仅需要合约交易权限）
3. **从小资金开始测试**
4. **定期检查持仓状态**

### API 配置要求
- 需要开通合约交易权限
- 建议限制API的IP白名单
- 不要给API提现权限
- 定期更换API密钥

## 交易日志

系统会记录以下文件：
- `tet_signals.log`: 完整的信号和交易日志
- `active_positions.json`: 当前持仓状态
- `signal_history.json`: 历史信号记录

## 监控和通知

### 交易通知
当执行自动交易时，系统会通过以下方式发送通知：
- 钉钉机器人消息
- Telegram消息
- 控制台输出
- 日志文件记录

### 风险管理通知
系统会在以下情况发送通知：
- 开仓成功/失败
- 止损触发
- 止盈触发
- 连接异常

## 常见问题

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
A: 查看 `active_positions.json` 文件或程序启动时的日志输出

### Q: 能否只卖出不买入？
A: 当前版本仅支持做多策略，不支持做空

### Q: 如何自定义风控参数？ ✨
A: 使用以下参数自定义风控设置：
- `--max-positions 3`: 最多同时3个持仓
- `--stop-loss 2.5`: 2.5%止损
- `--take-profit 10.0`: 10%止盈

### Q: 测试交易模式是什么？ ✨
A: 使用 `--test-trading` 启用测试模式，该模式会：
- 只执行一次开仓操作
- 使用较低的开仓条件便于测试
- 适合验证交易功能是否正常

## 示例场景

### 场景1: 保守测试（NEW✨）
```bash
# 小仓位、低风险测试
python fast_scanner.py --test-trading \
  --api-key "test_key" \
  --api-secret "test_secret" \
  --max-positions 1 \
  --stop-loss 1.5 \
  --take-profit 5.0
```

### 场景2: 中等风险配置
```bash
# 中等风险参数
python fast_scanner.py --enable-trading \
  --api-key "your_key" \
  --api-secret "your_secret" \
  --max-positions 3 \
  --stop-loss 2.5 \
  --take-profit 6.0
```

### 场景3: 激进交易配置
```bash
# 高风险高回报设置
python fast_scanner.py --enable-trading \
  --api-key "your_key" \
  --api-secret "your_secret" \
  --max-positions 5 \
  --stop-loss 4.0 \
  --take-profit 12.0 \
  --interval 30
```

### 场景4: 默认配置快速启动
```bash
# 使用所有默认风控参数
python fast_scanner.py --enable-trading
```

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