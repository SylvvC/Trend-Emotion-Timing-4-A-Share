# 信号过滤与交易触发机制详解

## 概述

本文档详细说明 `fast_scanner.py` 中的信号过滤和交易触发机制。系统采用**7层过滤机制**，信号必须**全部通过**才能触发交易。

## 过滤架构

```
信号生成 → 过滤层1-3 → filtered=True → 过滤层4-7 → 触发交易
         ↓                            ↓
   第一阶段：信号过滤            第二阶段：交易触发
   (1388-1428行)               (1835-1901行)
```

---

## 第一阶段：信号过滤阶段

### 过滤层1：Market Regime过滤

**位置**：`services/fast_scanner.py:1401-1406`
**函数**：`_check_regime_filter()` (1430-1466行)

#### 过滤规则

| Market Regime | BUY信号 | SELL信号 | 说明 |
|--------------|---------|----------|------|
| **BULL** | ✅ 通过 | ✅ 通过 | 牛市，积极开仓 |
| **BEAR** | ❌ **过滤** | ✅ 通过 | 熊市避免买入 |
| **RANGING** | ❌ **过滤** | ❌ **过滤** | 震荡市减少交易 |
| **TRANSITION** | ❌ **过滤** | ❌ **过滤** | 转折期等待确认 |
| **UNCERTAIN** | 仅STRONG_BUY | 仅STRONG_SELL | 只允许强信号 |

#### 代码逻辑

```python
def _check_regime_filter(self, signal_type: str, market_regime: str, symbol: str) -> bool:
    if market_regime == 'BULL':
        return True  # 牛市允许所有信号

    elif market_regime == 'BEAR':
        if signal_type in ['STRONG_BUY', 'BUY']:
            return False  # 熊市拒绝买入
        return True

    elif market_regime in ['RANGING', 'TRANSITION']:
        return False  # 震荡/转折期拒绝所有信号

    else:  # UNCERTAIN
        # 只允许强信号
        return signal_type in ['STRONG_BUY', 'STRONG_SELL']
```

#### 示例

```
场景1：
  signal_type = BUY
  market_regime = BEAR
  → 结果：❌ 过滤（熊市避免买入）

场景2：
  signal_type = BUY
  market_regime = UNCERTAIN
  → 结果：❌ 过滤（BUY不是强信号）

场景3：
  signal_type = STRONG_BUY
  market_regime = BULL
  → 结果：✅ 通过
```

**过滤比例预估**：30-50%

---

### 过滤层2：多时间框架验证

**位置**：`services/fast_scanner.py:1409-1411`
**函数**：`_apply_multi_timeframe_filters()` (1468-1506行)

#### 2.1 确认时间框架检查（Confirm Timeframe）

```python
if signal_type in ['STRONG_BUY', 'BUY']:
    if confirm_anchored_trend < 0.3:
        # 确认时间框架锚定趋势不足
        return False  # ❌ 过滤
```

**逻辑**：
- 主时间框架（如15m）发出BUY信号
- 确认时间框架（如30m）必须趋势向上（anchored_trend ≥ 0.3）
- 否则认为趋势不支持，过滤信号

#### 2.2 背景时间框架检查（Background Timeframe）

```python
if signal_type in ['STRONG_BUY', 'BUY']:
    # 检查1：背景趋势不能下跌
    if bg_anchored_trend < -0.3:
        return False  # ❌ 过滤

    # 检查2：背景状态不能是熊市
    if bg_regime == 'BEAR':
        return False  # ❌ 过滤
```

**逻辑**：
- 主时间框架（如15m）发出BUY信号
- 背景时间框架（如1h）必须不是明确下跌或熊市
- 大周期下跌时，小周期买入风险极高

#### 示例

```
场景1：
  主时间框架15m：BUY信号
  确认时间框架30m：anchored_trend = 0.2 (< 0.3)
  → 结果：❌ 过滤（30m趋势不支持）

场景2：
  主时间框架15m：BUY信号
  背景时间框架1h：market_regime = BEAR
  → 结果：❌ 过滤（1h熊市背景）

场景3：
  主时间框架15m：BUY信号
  确认时间框架30m：anchored_trend = 0.5 ✅
  背景时间框架1h：regime = BULL ✅
  → 结果：✅ 通过
```

**过滤比例预估**：20-40%

---

### 过滤层3：TET信号时机检查

**位置**：`services/fast_scanner.py:1414-1419`
**函数**：`_check_tet_signal_timing()` (1508-1525行)

#### 逻辑分支

```python
# 分支1：情绪转折时机（优先）
if emotion_sign_changed:
    return True  # ✅ 立即通过（TET理论核心时机）

# 分支2：连续信号确认
return consecutive_signals_required >= 2
```

#### 连续信号逻辑

**函数**：`_check_consecutive_signals()` (1528-1556行)

```python
第1次BUY信号 → count = 1 → ❌ 不通过（需要2次）
第2次BUY信号 → count = 2 → ✅ 通过
第3次BUY信号 → count = 3 → ✅ 通过

# 如果中间信号改变
第2次BUY信号 → count = 2 → ✅ 通过
第3次SELL信号 → count = 1（重置）→ ❌ 不通过
```

**参数**：
- `consecutive_signals_required = 2`（第353行）
- 同方向信号必须连续出现2次才通过

#### 示例

```
场景1：情绪转折优先
  emotion_sign_changed = True
  consecutive_count = 1（首次）
  → 结果：✅ 通过（情绪转折是最佳时机）

场景2：首次普通信号
  emotion_sign_changed = False
  consecutive_count = 1
  → 结果：❌ 过滤（需要第2次确认）

场景3：第二次确认
  emotion_sign_changed = False
  consecutive_count = 2
  → 结果：✅ 通过
```

**过滤比例预估**：约50%（首次信号）

---

### 关键：filtered=True 标记

**位置**：`services/fast_scanner.py:1422`

```python
# 只有通过以上3层过滤，才会设置
primary_signal['filtered'] = True
primary_signal['explanation'] += " [TET增强过滤: 通过]"
```

**重要性**：
- ✅ 这是进入交易触发阶段的**唯一通行证**
- ❌ 没有此标记，永远不会触发交易
- 📊 预估只有20-30%的信号能获得此标记

---

## 第二阶段：交易触发阶段

### 过滤层4：基础条件检查

**位置**：`services/fast_scanner.py:1836-1838`

```python
filtered = signal_data.get('filtered', False)

if not filtered:
    logger.debug(f"{symbol}: 信号未通过TET过滤")
    return False, 0.0  # ❌ 拒绝交易
```

**逻辑**：
- 必须在第一阶段获得 `filtered=True` 标记
- 这是交易触发的**硬性门槛**

---

### 过滤层5：回测式进场Gating

**位置**：`services/fast_scanner.py:1846-1853`

#### 多头Gating条件

```python
gating_ok = (
    crossed_buy_up AND                # 必须是阈值上穿（timing crossing）
    anchored_trend > 0.5 AND          # 锚定趋势强
    (低情绪 OR 情绪转折)               # 情绪条件满足其一
)

# 低情绪或转折定义
low_emotion_or_turn = (
    abs(emotion_index) < 0.2 OR       # emotion_neutral_threshold
    emotion_sign_changed              # 情绪符号变化
)
```

#### 空头Gating条件（镜像）

```python
gating_ok = (
    crossed_sell_down AND             # 必须是阈值下穿
    anchored_trend < -0.5 AND         # 锚定趋势弱
    (低情绪 OR 情绪转折)               # 情绪条件
)
```

#### 参数配置

- `emotion_neutral_threshold = 0.2`（第357行）
- `trend_threshold = 0.5`（第356行，引用tet_long_trend_threshold）

#### 示例

```
场景1：成功通过
  crossed_buy_up = True
  anchored_trend = 0.6
  emotion_index = -0.6（超卖，abs=0.6 > 0.2）
  emotion_sign_changed = True  ← 关键
  → low_emotion_or_turn = True
  → gating_ok = True ✅

场景2：失败 - 没有阈值上穿
  crossed_buy_up = False  ← 关键失败点
  anchored_trend = 0.7
  emotion_sign_changed = True
  → gating_ok = False ❌

场景3：失败 - 情绪条件不满足
  crossed_buy_up = True
  anchored_trend = 0.6
  emotion_index = -0.35（abs=0.35 > 0.2，不够低）
  emotion_sign_changed = False  ← 关键失败点
  → low_emotion_or_turn = False
  → gating_ok = False ❌
```

**过滤比例预估**：30-40%

---

### 过滤层6：冷却机制

**位置**：`services/fast_scanner.py:1855-1860`（多头）、1920-1921（空头）

```python
# 多头冷却检查
if isinstance(bar_index, int):
    last_idx = self.last_long_entry_bar_index.get(symbol)
    if last_idx is not None and (bar_index - last_idx) < self.cooldown_bars:
        logger.debug(f"{symbol}: 多头冷却中 {bar_index - last_idx}/{self.cooldown_bars}")
        return False, 0.0  # ❌ 过滤

    # 更新最后开仓K线索引
    self.last_long_entry_bar_index[symbol] = bar_index
```

#### 参数

- `cooldown_bars = 4`（第358行）
- 每个方向（多/空）独立冷却

#### 逻辑

```
K线100：开仓多头 → last_long_entry_bar_index = 100
K线101：BUY信号 → 101 - 100 = 1 < 4 → ❌ 冷却中
K线102：BUY信号 → 102 - 100 = 2 < 4 → ❌ 冷却中
K线103：BUY信号 → 103 - 100 = 3 < 4 → ❌ 冷却中
K线104：BUY信号 → 104 - 100 = 4 ≥ 4 → ✅ 冷却结束
```

#### 示例

```
场景1：冷却期内
  当前bar_index = 150
  last_long_entry_bar_index = 148
  差异 = 2 < 4
  → 结果：❌ 过滤（冷却中）

场景2：冷却期结束
  当前bar_index = 155
  last_long_entry_bar_index = 150
  差异 = 5 ≥ 4
  → 结果：✅ 通过
```

**过滤比例预估**：10-20%

---

### 过滤层7：TET三重验证

**位置**：`services/fast_scanner.py:1862-1888`（多头）

#### 7.1 锚定趋势强度检查

```python
if anchored_trend < self.tet_long_trend_threshold:
    logger.debug(f"{symbol}: 锚定趋势不够强 ({anchored_trend:.3f} < {self.tet_long_trend_threshold})")
    return False, 0.0  # ❌ 过滤
```

**参数**：`tet_long_trend_threshold = 0.5`（第349行）

---

#### 7.2 情绪状态检查 - 必须超卖

```python
if emotion_index > -self.tet_oversold_threshold:
    logger.debug(f"{symbol}: 情绪未超卖 ({emotion_index:.3f} > -{self.tet_oversold_threshold})")
    return False, 0.0  # ❌ 过滤
```

**参数**：`tet_oversold_threshold = 0.5`（第351行）

**逻辑**：
- 多头开仓：`emotion < -0.5`（超卖）
- 空头开仓：`emotion > 0.5`（超买）

**关键点**：
- ⚠️ 这是最常见的过滤原因之一
- ❌ `emotion = -0.45` 不通过（> -0.5）
- ✅ `emotion = -0.6` 通过（< -0.5）

---

#### 7.3 原始趋势确认

```python
if trend_score < 0.3:
    logger.debug(f"{symbol}: 原始趋势确认不足 ({trend_score:.3f} < 0.3)")
    return False, 0.0  # ❌ 过滤
```

**阈值**：固定 0.3

---

#### 7.4 市场状态检查（二次）

```python
if market_regime in ['BEAR', 'RANGING']:
    logger.debug(f"{symbol}: 市场状态不适合开仓 ({market_regime})")
    return False, 0.0  # ❌ 过滤
```

**逻辑**：
- 第一次在层1已检查，这里再次确认
- 防御性编程，确保不在BEAR/RANGING状态开多仓

---

#### 7.5 Timing强度检查

```python
min_timing = 1.0  # 生产模式基础要求
if self.test_trading:
    min_timing = 0.8  # 测试模式降低要求

if timing_value < min_timing:
    logger.debug(f"{symbol}: Timing强度不足 ({timing_value:.3f} < {min_timing})")
    return False, 0.0  # ❌ 过滤
```

**参数**：
- 生产模式：`timing ≥ 1.0`
- 测试模式：`timing ≥ 0.8`

---

#### 完整示例

```
场景1：全部通过
  anchored_trend = 0.75      ✅ (> 0.5)
  emotion_index = -0.6       ✅ (< -0.5)
  trend_score = 0.5          ✅ (> 0.3)
  market_regime = BULL       ✅
  timing_value = 1.3         ✅ (> 1.0)
  → 结果：✅ 触发交易

场景2：情绪不足
  anchored_trend = 0.7       ✅
  emotion_index = -0.45      ❌ (> -0.5，关键失败点)
  trend_score = 0.6          ✅
  market_regime = BULL       ✅
  timing_value = 1.2         ✅
  → 结果：❌ 过滤

场景3：Timing不足
  anchored_trend = 0.6       ✅
  emotion_index = -0.65      ✅
  trend_score = 0.4          ✅
  market_regime = BULL       ✅
  timing_value = 0.9         ❌ (< 1.0，关键失败点)
  → 结果：❌ 过滤
```

**过滤比例预估**：20-30%

---

## 完整流程示例

### 示例1：被层1过滤

```
交易对：BTC/USDT
参数：
  timing = 1.2
  anchored_trend = 0.6
  emotion = -0.3
  market_regime = UNCERTAIN
  signal_type = BUY
  emotion_sign_changed = False

过滤流程：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第一阶段：信号过滤
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

层1：Market Regime过滤
  - market_regime = UNCERTAIN
  - signal_type = BUY（不是STRONG_BUY）
  → 结果：❌ 过滤

结论：第1层就被过滤，不设置 filtered=True
     → 永远不会进入交易触发阶段
```

---

### 示例2：通过层1-3，在层7.2失败

```
交易对：ETH/USDT
参数：
  timing = 1.1
  anchored_trend = 0.7
  emotion = -0.45  ← 关键
  trend_score = 0.5
  market_regime = BULL
  signal_type = BUY
  confirm_anchored_trend = 0.5
  bg_regime = BULL
  emotion_sign_changed = True
  crossed_buy_up = True
  bar_index = 100（首次）

过滤流程：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第一阶段：信号过滤
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

层1：Market Regime过滤
  - market_regime = BULL
  → 结果：✅ 通过

层2：多时间框架验证
  2.1 确认时间框架：confirm_anchored_trend = 0.5 ≥ 0.3
      → ✅ 通过
  2.2 背景时间框架：bg_regime = BULL
      → ✅ 通过

层3：TET信号时机检查
  - emotion_sign_changed = True
  → 结果：✅ 立即通过（情绪转折优先）

设置 filtered = True ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第二阶段：交易触发
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

层4：基础条件检查
  - filtered = True
  → 结果：✅ 通过

层5：回测式进场Gating
  - crossed_buy_up = True ✅
  - anchored_trend = 0.7 > 0.5 ✅
  - emotion_sign_changed = True → low_emotion_or_turn = True ✅
  → gating_ok = True
  → 结果：✅ 通过

层6：冷却机制
  - 首次开仓，无历史记录
  → 结果：✅ 通过

层7：TET三重验证
  7.1 锚定趋势：0.7 ≥ 0.5 → ✅ 通过
  7.2 情绪超卖：-0.45 > -0.5 → ❌ 过滤（关键失败点）

结论：虽然信号通过了过滤（filtered=True），
     但情绪未达超卖阈值，不满足开仓条件
```

---

### 示例3：完全通过，触发交易

```
交易对：SOL/USDT
参数：
  timing = 1.3
  anchored_trend = 0.75
  emotion = -0.6  ← 关键：足够超卖
  trend_score = 0.5
  market_regime = BULL
  signal_type = STRONG_BUY
  confirm_anchored_trend = 0.6
  bg_regime = BULL
  bg_anchored_trend = 0.4
  emotion_sign_changed = True
  crossed_buy_up = True
  bar_index = 200（首次）

过滤流程：
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第一阶段：信号过滤
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

层1：Market Regime过滤
  - market_regime = BULL
  - signal_type = STRONG_BUY
  → 结果：✅ 通过

层2：多时间框架验证
  2.1 确认时间框架：0.6 ≥ 0.3 → ✅ 通过
  2.2 背景时间框架：
      - bg_anchored_trend = 0.4 > -0.3 → ✅ 通过
      - bg_regime = BULL（不是BEAR）→ ✅ 通过

层3：TET信号时机检查
  - emotion_sign_changed = True
  → 结果：✅ 通过（情绪转折优先）

设置 filtered = True ✅

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
第二阶段：交易触发
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

层4：基础条件检查
  - filtered = True → ✅ 通过

层5：回测式进场Gating
  - crossed_buy_up = True ✅
  - anchored_trend = 0.75 > 0.5 ✅
  - emotion_sign_changed = True ✅
  → gating_ok = True → ✅ 通过

层6：冷却机制
  - 首次开仓 → ✅ 通过

层7：TET三重验证
  7.1 锚定趋势：0.75 ≥ 0.5 → ✅ 通过
  7.2 情绪超卖：-0.6 < -0.5 → ✅ 通过（关键）
  7.3 原始趋势：0.5 ≥ 0.3 → ✅ 通过
  7.4 市场状态：BULL → ✅ 通过
  7.5 Timing强度：1.3 ≥ 1.0 → ✅ 通过

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
结果：✅ 触发交易！
     计算仓位倍数并执行开仓
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

## 统计分析

### 各层过滤比例预估

| 过滤层 | 名称 | 预估过滤比例 | 累积通过率 |
|--------|------|-------------|-----------|
| 层1 | Market Regime | 30-50% | 50-70% |
| 层2 | 多时间框架验证 | 20-40% | 30-56% |
| 层3 | TET信号时机 | 50% | 15-28% |
| **filtered=True** | **信号过滤阶段完成** | - | **15-28%** |
| 层4 | 基础条件 | 0% | 15-28% |
| 层5 | Gating机制 | 30-40% | 9-20% |
| 层6 | 冷却机制 | 10-20% | 7-18% |
| 层7 | TET三重验证 | 20-30% | **5-13%** |

**最终触发率**：约 **5-13%** 的信号最终触发交易

---

### 最常见的过滤原因（降序）

| 排名 | 原因 | 过滤层 | 预估占比 | 典型场景 |
|------|------|--------|---------|---------|
| 1 | **连续信号不足** | 层3 | 35% | 首次BUY信号，需第2次确认 |
| 2 | **情绪未达超卖** | 层7.2 | 25% | emotion=-0.45（需<-0.5） |
| 3 | **Market Regime不适合** | 层1 | 20% | RANGING/TRANSITION/UNCERTAIN+弱信号 |
| 4 | **多时间框架不对齐** | 层2 | 10% | 背景时间框架BEAR或下跌 |
| 5 | **Gating条件不满足** | 层5 | 5% | 没有阈值上穿或情绪条件不满足 |
| 6 | **冷却期限制** | 层6 | 3% | 4根K线内重复信号 |
| 7 | **其他TET条件** | 层7 | 2% | timing不足、趋势不足等 |

---

### 最严格的三个条件

#### 1. emotion < -0.5（超卖阈值）

**位置**：层7.2
**问题**：很多信号卡在 -0.3 到 -0.5 之间

```
emotion = -0.3 → ❌ 不通过
emotion = -0.45 → ❌ 不通过
emotion = -0.5 → ❌ 不通过（边界值）
emotion = -0.51 → ✅ 通过
```

#### 2. 连续信号确认（consecutive_signals_required = 2）

**位置**：层3
**问题**：第1次信号必须等待第2次

```
扫描周期1：BUY（count=1）→ ❌ 等待确认
扫描周期2：BUY（count=2）→ ✅ 触发
```

#### 3. Market Regime = BULL（或UNCERTAIN+STRONG信号）

**位置**：层1
**问题**：其他状态大量过滤

```
BULL → 通过率 100%
BEAR → 通过率 0%（买入）
RANGING → 通过率 0%
TRANSITION → 通过率 0%
UNCERTAIN → 通过率 50%（仅强信号）
```

---

## 系统设计理念

### 核心思想

```
宁可错过（Miss），不可错做（Wrong Trade）
```

### 设计目标

| 目标 | 实现方式 |
|------|---------|
| **高质量交易** | 7层过滤确保只在最佳时机开仓 |
| **风险控制** | 多重验证（趋势+情绪+时机+多周期） |
| **TET理论执行** | 严格遵守趋势-情绪-时机三要素 |
| **避免过度交易** | 冷却机制、连续信号确认 |
| **市场适应** | 根据market regime动态调整策略 |

### 权衡取舍

#### ✅ 优势
- 信号质量极高
- 风险可控
- 理论一致性强
- 过滤噪音有效

#### ⚠️ 代价
- **信号触发率低**（5-13%）
- 可能错过部分机会
- 需要耐心等待
- 对参数敏感

---

## 参数配置汇总

### 关键阈值参数

| 参数名 | 默认值 | 位置 | 用途 |
|--------|--------|------|------|
| `tet_long_trend_threshold` | 0.5 | 349行 | 多头锚定趋势最低要求 |
| `tet_short_trend_threshold` | -0.5 | 350行 | 空头锚定趋势最低要求 |
| `tet_oversold_threshold` | 0.5 | 351行 | 超卖阈值（emotion < -0.5买入） |
| `tet_overbought_threshold` | 0.5 | 352行 | 超买阈值（emotion > 0.5卖出） |
| `consecutive_signals_required` | 2 | 353行 | 连续信号确认次数 |
| `emotion_neutral_threshold` | 0.2 | 357行 | 低情绪阈值（gating条件） |
| `cooldown_bars` | 4 | 358行 | 冷却K线数（每方向独立） |

### 多时间框架阈值

| 检查项 | 阈值 | 位置 |
|--------|------|------|
| 确认时间框架锚定趋势 | 0.3 | 1482行 |
| 背景时间框架锚定趋势 | -0.3 | 1495行 |
| 原始趋势确认 | 0.3 | 1872行 |

### Timing阈值

| 模式 | 阈值 | 位置 |
|------|------|------|
| 生产模式 | 1.0 | 1882行 |
| 测试模式 | 0.8 | 1884行 |

---

## 调试建议

### 查看过滤日志

```python
# 层1过滤日志
logger.info(f"🚫 {symbol}: TET市场状态过滤生效 - {signal_type} → HOLD (状态: {market_regime})")

# 层2过滤日志
logger.info(f"📉 {symbol}: {confirm_timeframe}锚定趋势不足 ({confirm_anchored_trend:.3f} < 0.3)")
logger.info(f"🐻 {symbol}: {background_timeframe}熊市背景过滤")

# 层3过滤日志
logger.info(f"⏰ {symbol}: 非情绪转折期，需要连续信号确认")

# 层5过滤日志
logger.debug(f"{symbol}: 回测式gating未通过（多头）")

# 层6过滤日志
logger.debug(f"{symbol}: 多头冷却中 {bar_index - last_idx}/{cooldown_bars}")

# 层7过滤日志
logger.debug(f"{symbol}: 情绪未超卖 ({emotion_index:.3f} > -{tet_oversold_threshold})")
logger.debug(f"{symbol}: Timing强度不足 ({timing_value:.3f} < {min_timing})")
```

### 检查信号状态

```python
# 检查是否获得 filtered=True
if signal.get('filtered', False):
    print("✅ 通过信号过滤阶段")
else:
    print("❌ 未通过信号过滤阶段")

# 检查market_regime
regime = signal.get('market_regime', 'UNKNOWN')
print(f"Market Regime: {regime}")

# 检查关键指标
emotion = signal.get('emotion_index', 0)
print(f"Emotion: {emotion} (需要 < -0.5)")

anchored = signal.get('anchored_trend', 0)
print(f"Anchored Trend: {anchored} (需要 > 0.5)")
```

---

## 修改建议

### 如果想提高触发率

#### 方案1：降低情绪阈值
```python
# 原值
self.tet_oversold_threshold = 0.5

# 调整为
self.tet_oversold_threshold = 0.4  # 更容易触发
```

#### 方案2：减少连续信号要求
```python
# 原值
self.consecutive_signals_required = 2

# 调整为
self.consecutive_signals_required = 1  # 首次即可触发
```

#### 方案3：放宽Gating条件
```python
# 原值
self.emotion_neutral_threshold = 0.2

# 调整为
self.emotion_neutral_threshold = 0.3  # 更宽松的低情绪定义
```

### 如果想更保守

#### 提高情绪阈值
```python
self.tet_oversold_threshold = 0.6  # 需要更深超卖
```

#### 增加连续信号要求
```python
self.consecutive_signals_required = 3  # 需要3次确认
```

#### 延长冷却期
```python
self.cooldown_bars = 8  # 增加到8根K线
```

---

## 总结

### 过滤机制特点

1. **多层级防御**：7层过滤确保交易质量
2. **TET理论导向**：严格执行趋势-情绪-时机验证
3. **多周期验证**：确认和背景时间框架双重检查
4. **动态适应**：根据market regime调整策略
5. **风险优先**：宁可错过，不可错做

### 关键数据

- **信号过滤通过率**：15-28%（获得filtered=True）
- **最终触发率**：5-13%（实际开仓）
- **最常见过滤原因**：连续信号不足（35%）、情绪未超卖（25%）
- **最严格条件**：emotion < -0.5、连续确认、BULL regime

### 设计权衡

| 方面 | 现状 | 优化方向 |
|------|------|---------|
| **信号质量** | ⭐⭐⭐⭐⭐ | 已达最优 |
| **触发频率** | ⭐⭐ | 可适当放宽 |
| **风险控制** | ⭐⭐⭐⭐⭐ | 已达最优 |
| **理论一致** | ⭐⭐⭐⭐⭐ | 已达最优 |

---

**文档版本**：v1.0
**最后更新**：2025-01-17
**相关代码**：`services/fast_scanner.py`
