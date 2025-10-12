# 回测脚本开平仓触发条件与参数说明

本文档解释 `backtest/test_indicators.py` 中的信号计算、开仓/平仓触发条件以及完整的命令行参数含义，便于在 15m / 1h 等不同周期下做参数网格搜索与稳健性评估。

## 总览

- 核心框架：Trend–Emotion–Timing（TET）。
- 关键指标：
  - TrendScore：由 40 个趋势指标加权平均得到，范围约 `[-1, +1]`。
  - EmotionIndex：由 12 个震荡类/蜡烛统计指标加权平均得到，范围约 `[-1, +1]`。
  - AnchoredTrendScore：仅在情绪符号变化或超时强制更新时，记录新的趋势得分（避免高情绪期评估趋势）。
  - TimingIndicator：`Timing = AnchoredTrendScore - EmotionIndex`，范围约 `[-2, +2]`。

## 信号生成流程

1. 计算 `TrendScore`、`EmotionIndex`。
2. 通过锚定机制计算 `AnchoredTrendScore`：
   - 遇到情绪符号变化（含到/离开零）或锚定超时，更新锚定趋势；否则沿用上一值。
3. 计算 `TimingIndicator = AnchoredTrendScore - EmotionIndex`。
4. 在每根 K 线上检查 Timing 是否“跨越”设定阈值，并结合锚定趋势与低情绪期进行开仓过滤，同时生成平仓信号。

## 开仓触发条件（Entry）

长仓（BUY）：
- 条件同时满足：
  - `Timing` 向上穿越 `buy_threshold`（当前值 > 阈值 且 前一根 ≤ 阈值）。
  - `AnchoredTrendScore > trend_threshold`（仅在强趋势背景下入场）。
  - 低情绪或刚发生情绪符号变化：`|EmotionIndex| < emotion_neutral_threshold` 或 `detect_emotion_sign_changes[i] == True`。
  - 冷却限制：距上次长仓入场至少 `cooldown_bars` 根 K 线。

短仓（SELL）：
- 条件同时满足：
  - `Timing` 向下穿越 `sell_threshold`（当前值 < 阈值 且 前一根 ≥ 阈值）。
  - `AnchoredTrendScore < -trend_threshold`。
  - 低情绪或刚发生情绪符号变化。
  - 冷却限制：距上次短仓入场至少 `cooldown_bars` 根 K 线。

说明：长/短仓开仓前若存在相反方向持仓，将先行平仓再开反向仓位。

## 平仓触发条件（Exit）

支持两种退出模式：严格反向退出（counter-signal）与组合退出（默认）。

严格反向退出（`use_strict_counter_exit = True`）
- 多头平仓：`Timing` 向下穿越 `-counter_exit_threshold`。
- 空头平仓：`Timing` 向上穿越 `+counter_exit_threshold`。

组合退出（`use_strict_counter_exit = False`）
- 多头平仓（满足其一）：
  - `Timing` 向下穿越 `exit_long_threshold`（默认 0）。
  - `AnchoredTrendScore` 由正转非正（趋势转弱）。
  - `EmotionIndex > extreme_emotion_threshold` 且 `Timing` 走弱（防止过热回吐）。
- 空头平仓（满足其一）：
  - `Timing` 向上穿越 `exit_short_threshold`（默认 0）。
  - `AnchoredTrendScore` 由负转非负（趋势转强）。
  - `EmotionIndex < -extreme_emotion_threshold` 且 `Timing` 走强（防止过冷反弹）。

其他平仓约束：
- 最小持仓期：若从开仓到当前不足 `min_hold_bars` 根 K 线，则忽略退出信号（避免过早离场）。

## 成本/滑点模型

- 在每次平仓时，逐笔收益（百分比）会扣除双边成本：
  - 单边吃单费率：`taker_fee_rate`（默认 0.001，即 0.1%）。
  - 单边滑点：`slippage_bps`（默认 5，即 0.05%）。
  - 回合成本约为 `2 × (taker_fee_rate + slippage_bps/10000) × 100%`（以百分比表示）。

## 命令行参数说明

核心参数：
- `--timeframe`：K 线周期（默认 `15m`，可选 `15m, 30m, 1h, 4h, 1d`）。
- `--days`：拉取历史天数（默认 30）。
- `--buy-threshold`：做多 `Timing` 触发阈值（默认 +1.0，建议在 15m 上试 +1.2~+1.4）。
- `--sell-threshold`：做空 `Timing` 触发阈值（默认 −1.0，建议在 15m 上试 −1.2~−1.4）。

过滤参数：
- `--trend-threshold`：锚定趋势最小强度（默认 0.5；建议 0.6~0.7）。
- `--emotion-neutral-threshold`：低情绪窗口阈值，`|Emotion| < 此值` 视为低情绪（默认 0.2；建议 0.10~0.15）。
- `--extreme-emotion-threshold`：极端情绪阈值（默认 0.5）。

退出与持有参数：
- `--exit-long-threshold`、`--exit-short-threshold`：组合退出模式的 Timing 出场阈值（默认 0）。
- `--use-strict-counter-exit`：开启严格反向退出（无参数值，为开关）。
- `--counter-exit-threshold`：严格反向退出的 Timing 绝对阈值（默认 1.0）。
- `--cooldown-bars`：进场冷却 K 线数（默认 4；建议 6~10）。
- `--min-hold-bars`：最小持仓 K 线数（默认 4；建议与目标持有期匹配）。

成本参数：
- `--taker-fee-rate`：单边吃单费率（默认 0.001=0.1%）。
- `--slippage-bps`：单边滑点 bps（默认 5=0.05%）。

## 运行示例

低频高质（15m）：

```bash
python backtest/test_indicators.py \
  --batch --days 30 --timeframe 15m \
  --buy-threshold 1.3 --sell-threshold -1.3 \
  --trend-threshold 0.7 --emotion-neutral-threshold 0.15 \
  --cooldown-bars 8 --min-hold-bars 8 \
  --use-strict-counter-exit --counter-exit-threshold 1.0 \
  --taker-fee-rate 0.001 --slippage-bps 5
```

中频折中（15m）：

```bash
python backtest/test_indicators.py \
  --batch --days 30 --timeframe 15m \
  --buy-threshold 1.2 --sell-threshold -1.2 \
  --trend-threshold 0.6 --emotion-neutral-threshold 0.15 \
  --cooldown-bars 6 --min-hold-bars 6 \
  --use-strict-counter-exit --counter-exit-threshold 1.0 \
  --taker-fee-rate 0.001 --slippage-bps 5
```

## 使用建议

- 在 1h 时框上验证分箱单调性与单笔期望（Timing 的中等正向分箱在更长持有期常更稳健）。
- 建立标的白/黑名单（如 ETH/BTC/ADA/XRP 优先；对 DOGE/BNB/XRP/DOT 采用更严阈值或剔除）。
- 引入 ATR 最小波动过滤（可在后续版本接入 CLI）：仅当“预期波动 > 回合成本 + 缓冲”时方可入场。

