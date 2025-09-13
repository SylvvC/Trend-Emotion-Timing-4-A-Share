# TET 自动合约交易功能说明

## 概述

本系统新增了自动合约交易功能，可以在触发买入信号警告时自动执行合约交易。该功能设计为保守稳健的交易策略，仅执行做多操作。

## 核心特性

### 交易参数
- **杠杆倍数**: 默认20倍（可调整）
- **仓位大小**: 默认200 USDT（可调整）
- **实际保证金**: 10 USDT（200 USDT ÷ 20倍杠杆）
- **交易方向**: 仅做多（Long Only）
- **执行方式**: 市价单开仓

### 触发条件
只有在满足以下条件时才会执行自动交易：
1. **信号类型**: STRONG_BUY 或 BUY
2. **时机指标**: timing_value >= 1.6
3. **置信度**: confidence >= 80%
4. **持仓限制**: 最多同时持有5个仓位

### 风险管理
- **止损**: 5%（入场价格的5%下跌时止损）
- **止盈**: 15%（入场价格的15%上涨时止盈）
- **最大持仓**: 5个币种同时持仓
- **重复开仓保护**: 已有持仓的币种不会重复开仓

## 启动方式

### 1. 基础监控（不启用交易）
```bash
python start_monitor.py
```

### 2. 启用自动交易（测试网）
```bash
python start_monitor.py \
  --enable-trading \
  --api-key "your_api_key" \
  --api-secret "your_api_secret" \
  --leverage 20 \
  --position-size 200 \
  --testnet
```

### 3. 生产环境交易（真实资金）
```bash
python start_monitor.py \
  --enable-trading \
  --api-key "your_api_key" \
  --api-secret "your_api_secret" \
  --leverage 20 \
  --position-size 200
```

## 参数说明

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--enable-trading` | 启用自动交易 | False | `--enable-trading` |
| `--api-key` | 交易所API密钥 | None | `--api-key "your_key"` |
| `--api-secret` | 交易所API密文 | None | `--api-secret "your_secret"` |
| `--leverage` | 杠杆倍数 | 20 | `--leverage 10` |
| `--position-size` | 仓位大小(USDT) | 200.0 | `--position-size 100` |
| `--testnet` | 使用测试网 | True | `--testnet` |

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

## 示例场景

### 场景1: 保守测试
```bash
# 小仓位测试网交易
python start_monitor.py \
  --enable-trading \
  --api-key "test_key" \
  --api-secret "test_secret" \
  --leverage 5 \
  --position-size 50 \
  --testnet
```

### 场景2: 正常生产
```bash
# 正常参数生产交易
python start_monitor.py \
  --enable-trading \
  --api-key "prod_key" \
  --api-secret "prod_secret" \
  --leverage 20 \
  --position-size 200 \
  --symbols default \
  --timeframe 30m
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