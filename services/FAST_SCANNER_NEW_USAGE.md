# fast_scanner_new 使用说明

独立快速扫描器（test_indicators 机制），移除了 TET 三重验证，信号/开仓规则与回测脚本一致；保留数据读取、Redis、告警、交易对接等能力。

## 启动

- 单次扫描：
```
python services/fast_scanner_new.py --once --timeframe 15m --buy-threshold 1.2 --sell-threshold -1.2
```

- 持续扫描：
```
python services/fast_scanner_new.py --interval 60 --timeframe 15m --buy-threshold 1.2 --sell-threshold -1.2
```

## 告警

- 钉钉：
```
--dingtalk-webhook <url> --dingtalk-secret <secret>
```

- Telegram：
```
--telegram-token <bot_token> --telegram-chat-id <chat_id>
```

- 告警触发：
  - 非 HOLD 信号，且置信度 ≥ `--alert-confidence`（默认 75）
  - 买向：`timing >= buy_threshold`；卖向：`timing <= sell_threshold`

## 交易

- 启用交易：
```
--enable-trading --api-key <key> --api-secret <secret>
```

- 测试交易（仅开一次）：
```
--test-trading
```

- 平仓策略：
  - 反向信号平仓（默认）：`--prefer-counter-exit`（默认已启用）
  - 若希望仅用止盈/止损出场，使用 `--no-prefer-counter-exit`，并在实例化时设置 `stop_loss_pct`/`take_profit_pct`

## 核心参数

- 强阈值（决定 STRONG_* 与告警触发）：
  - `--buy-threshold`（默认 1.0），`--sell-threshold`（默认 -1.0）

- 入场 gating（test_indicators 规则）：
  - `--trend-threshold`（锚定趋势阈值，默认 0.7）
  - `--emotion-neutral-threshold`（低情绪阈值，默认 0.15）
  - `--cooldown-bars`（同向入场冷却K线数，默认 8）

- 出场建议（不自动触发交易，仅用于日志/分析）：
  - `--use-strict-counter-exit` + `--counter-exit-threshold`
  - 或 `--exit-long-threshold` / `--exit-short-threshold` + `--extreme-emotion-threshold`

## 说明

- 本脚本从 Redis 读取 K 线数据：`tet:kline:<timeframe>:<symbol>`
- 指标计算：`TechnicalIndicators` + `AnchoringMechanism`
- 强信号开仓：仅 `STRONG_BUY/STRONG_SELL` 会触发交易执行
- 需要将告警/交易密钥通过参数传入；默认无网络与交易不报错但不会发送提醒或下单

