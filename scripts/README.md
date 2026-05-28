# TET Framework - Scripts 使用指南

> Trend-Emotion-Timing (TET) 框架脚本集合
> 用于启动、管理和监控多时间框架交易信号系统

---

## 📑 目录

- [快速开始](#快速开始)
- [核心启动脚本](#核心启动脚本)
- [管理脚本](#管理脚本)
- [工具脚本](#工具脚本)
- [服务架构](#服务架构)
- [常见问题](#常见问题)

---

## 🚀 快速开始

### 最简单的启动方式

```batch
# 双击运行
start_multi_timeframe.bat
```

选择模式：
- **[1] Quick模式**：15m + 1h 双时间框架（推荐日常使用）
- **[2] Full模式**：15m + 30m + 1h 三时间框架
- **[3] All模式**：15m + 30m + 1h + 4h 四时间框架
- **[4] Custom模式**：自定义时间框架组合
- **[5] Scanner-only模式**：仅启动扫描服务（不启动数据更新）

### 停止所有服务

```batch
stop_all_monitoring.bat
```

选择 **[5] 停止所有TET服务**

### 检查运行状态

```batch
check_monitoring_status.bat
```

---

## 📂 核心启动脚本

### 1. start_multi_timeframe.bat ⭐ **推荐主力脚本**

**功能**：多时间框架并行监控启动器

**特点**：
- ✅ 支持5种启动模式
- ✅ 自动启动全局增强数据服务（OI、Liquidation、Orderbook）
- ✅ 每个时间框架独立运行，互不干扰
- ✅ 智能服务管理，避免重复启动

**启动的服务**：

| 服务类型 | 说明 | 窗口标题 |
|---------|------|----------|
| 全局服务 | Open Interest数据收集 | `TET-OI` |
| 全局服务 | Liquidation清算数据收集 | `TET-LIQ` |
| 全局服务 | Orderbook订单簿数据收集 | `TET-ORDERBOOK` |
| 时间框架服务 | 数据更新服务 | `TET-Data-{timeframe}` |
| 时间框架服务 | 信号扫描服务 | `TET-Scanner-{timeframe}` |
| 时间框架服务 | 信号展示面板 | `TET-Dashboard-{timeframe}` |

**使用示例**：

```batch
# 方式1：双击启动，交互式选择
start_multi_timeframe.bat

# 方式2：命令行快速启动
start_multi_timeframe.bat
# 输入 1 (Quick模式)
```

**模式说明**：

```
[1] Quick模式 - 15m + 1h 双时间框架
    适合：日内交易 + 中期趋势确认
    服务数：2个时间框架 × 3个服务 + 3个全局服务 = 9个服务

[2] Full模式 - 15m + 30m + 1h 三时间框架
    适合：多周期验证，减少假信号
    服务数：3个时间框架 × 3个服务 + 3个全局服务 = 12个服务

[3] All模式 - 15m + 30m + 1h + 4h 四时间框架
    适合：全周期覆盖，长短期结合
    服务数：4个时间框架 × 3个服务 + 3个全局服务 = 15个服务

[4] Custom模式 - 自定义组合
    示例输入：15m 4h
    适合：特定交易策略

[5] Scanner-only模式 - 仅扫描服务
    适合：使用已有数据，快速测试信号
    注意：需要数据已预先更新
```

**API访问地址**：

```
# 15分钟时间框架买入排行
http://localhost:8080/leaderboard/buy?timeframe=15m

# 1小时时间框架卖出排行
http://localhost:8080/leaderboard/sell?timeframe=1h

# 网页版排行榜（自动）
http://localhost:8080/leaderboard/html

# API文档
http://localhost:8080/docs
```

---

### 2. start_tet_services.bat

**功能**：单时间框架服务启动器

**特点**：
- ✅ 简单快速，适合单一时间框架监控
- ✅ 支持环境变量自定义时间框架
- ⚠️ 不包含全局增强数据服务（需单独启动）

**默认配置**：
- 时间框架：15m（可通过环境变量修改）
- 扫描间隔：默认值（data_updater: 90s, scanner: 5s, dashboard: 10s）

**使用方法**：

```batch
# 方式1：使用默认15m时间框架
start_tet_services.bat

# 方式2：自定义时间框架
set TET_TIMEFRAME=1h
start_tet_services.bat

# 方式3：命令行一次性设置
set TET_TIMEFRAME=4h & start_tet_services.bat
```

**支持的时间框架**：
- `15m` - 15分钟
- `30m` - 30分钟
- `1h` - 1小时
- `2h` - 2小时
- `4h` - 4小时
- `1d` - 1天

**启动的服务**：
1. 数据更新服务 - `TET-DataUpdater-{timeframe}`
2. 快速扫描服务 - `TET-FastScanner-{timeframe}`
3. 信号展示面板 - `TET-Dashboard-{timeframe}`

**注意事项**：
- 🔴 不会启动全局增强数据服务（OI/LIQ/ORDERBOOK）
- 🔴 如果需要增强指标，请先手动启动全局服务或使用 `start_multi_timeframe.bat`

---

## 🛠️ 管理脚本

### 3. stop_all_monitoring.bat

**功能**：停止所有TET监控服务

**特点**：
- ✅ 支持选择性停止特定类型服务
- ✅ 支持一键停止所有服务
- ✅ **已修复**：现在会正确停止全局增强数据服务
- ✅ 安全确认机制（强制终止Python进程时）

**使用方法**：

```batch
stop_all_monitoring.bat
```

**停止选项**：

```
[1] 停止所有TET数据更新服务
    作用：停止所有时间框架的数据更新，但保留扫描和面板

[2] 停止所有TET信号扫描服务
    作用：停止信号扫描，但保留数据更新

[3] 停止所有TET信号面板
    作用：停止展示面板，但保留后台服务

[4] 停止榜单API服务
    作用：停止HTTP API服务

[5] 停止所有TET服务 ⭐ 推荐
    作用：停止所有TET相关服务（包括全局增强数据服务）

[6] 强制终止所有Python进程 ⚠️ 谨慎使用
    作用：强制终止所有Python进程（包括非TET进程）
    警告：会影响其他Python程序！
```

**停止的服务包括**：
- ✅ 所有时间框架的数据更新服务
- ✅ 所有时间框架的信号扫描服务
- ✅ 所有时间框架的信号面板
- ✅ 榜单API服务
- ✅ **全局增强数据服务**（OI、Liquidation、Orderbook）

**使用场景**：

```batch
# 场景1：需要重启服务
stop_all_monitoring.bat
# 选择 [5]
# 然后重新运行 start_multi_timeframe.bat

# 场景2：切换时间框架组合
stop_all_monitoring.bat
# 选择 [5]
# 然后启动新的时间框架组合

# 场景3：释放系统资源
stop_all_monitoring.bat
# 选择 [5]
```

---

### 4. check_monitoring_status.bat

**功能**：检查TET监控服务运行状态

**特点**：
- ✅ 实时显示所有运行中的服务
- ✅ **已修复**：现在会检查全局增强数据服务
- ✅ 分类统计服务数量
- ✅ 提供健康状态判断

**使用方法**：

```batch
check_monitoring_status.bat
```

**输出示例**：

```
=====================================================
        TET多时间框架监控状态检查器
=====================================================

🔍 检查运行中的TET服务...

📊 数据更新服务:
  ✅ "python.exe","TET-Data-15m"
  ✅ "python.exe","TET-Data-1h"

🔍 信号扫描服务:
  ✅ "python.exe","TET-Scanner-15m"
  ✅ "python.exe","TET-Scanner-1h"

📈 信号面板服务:
  ✅ "python.exe","TET-Dashboard-15m"
  ✅ "python.exe","TET-Dashboard-1h"

🌐 API服务:
  ✅ "python.exe","TET-API"

🔧 全局增强数据服务:
  ✅ OI服务运行中
  ✅ Liquidation服务运行中
  ✅ Orderbook服务运行中

=====================================================
                   状态总览
=====================================================

📊 数据更新服务: 2 个
🔍 信号扫描服务: 2 个
📈 信号面板服务: 2 个
🌐 API服务:      1 个
🔧 全局增强服务: 3 个

🎯 总计运行服务: 10 个

✅ TET监控系统正在运行

💡 提示:
  - 完整的时间框架监控需要3个服务 (数据+扫描+面板)
  - API服务为所有时间框架提供统一接口
  - 全局增强服务(OI/LIQ/ORDERBOOK)为所有时间框架提供增强数据
  - 可通过窗口标题识别不同时间框架的服务
```

**健康状态判断**：

```
✅ 完全健康状态（Quick模式示例）：
   - 数据更新服务: 2 个（15m, 1h）
   - 信号扫描服务: 2 个
   - 信号面板服务: 2 个
   - API服务: 1 个
   - 全局增强服务: 3 个（OI, LIQ, ORDERBOOK）
   总计: 10 个服务

⚠️ 部分运行（缺少全局服务）：
   - 时间框架服务正常，但缺少全局增强数据服务
   - 建议：启动全局服务以支持增强指标

❌ 未运行：
   - 总计运行服务: 0 个
   - 建议：运行 start_multi_timeframe.bat 启动监控
```

---

## 🔧 工具脚本

### 5. debug_signal_data.py

**功能**：调试Redis中的信号数据

**使用方法**：

```bash
python scripts/debug_signal_data.py
```

**功能说明**：
- 查看Redis中存储的信号数据
- 检查数据格式和完整性
- 调试信号计算问题

---

### 6. inspect_liq_redis.py

**功能**：检查Redis中的清算数据

**使用方法**：

```bash
python scripts/inspect_liq_redis.py
```

**功能说明**：
- 查看清算数据收集情况
- 检查数据时效性
- 调试Liquidation WebSocket服务

---

### 7. trading_example.py

**功能**：TET框架交易示例代码

**使用方法**：

```bash
python scripts/trading_example.py
```

**功能说明**：
- 展示如何使用TET框架API
- 交易逻辑示例
- 学习参考代码

---

### 8. start_tet_services.sh

**功能**：Linux/macOS启动脚本

**使用方法**：

```bash
# 添加执行权限
chmod +x scripts/start_tet_services.sh

# 运行
./scripts/start_tet_services.sh
```

**注意**：
- 仅适用于Linux/macOS系统
- Windows用户使用 `.bat` 脚本

---

## 🏗️ 服务架构

### 完整服务架构图

```
┌─────────────────────────────────────────────────────────────┐
│                    TET监控服务架构                           │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                   全局增强数据服务 (共享)                     │
├─────────────────────────────────────────────────────────────┤
│  TET-OI         │ Open Interest 数据收集 (Redis DB 0)       │
│  TET-LIQ        │ Liquidation 清算数据 (Redis DB 1)         │
│  TET-ORDERBOOK  │ Orderbook 订单簿数据 (Redis DB 2)         │
└─────────────────────────────────────────────────────────────┘
                              ↓
                    为所有时间框架提供增强数据
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                 时间框架独立服务 (每个时间框架)               │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐│
│  │  TET-Data-15m   │  │  TET-Data-1h    │  │ TET-Data-4h  ││
│  │  数据更新服务    │  │  数据更新服务    │  │ 数据更新服务  ││
│  │  (90秒间隔)      │  │  (90秒间隔)      │  │ (90秒间隔)    ││
│  └────────┬────────┘  └────────┬────────┘  └──────┬───────┘│
│           ↓                    ↓                   ↓         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐│
│  │ TET-Scanner-15m │  │ TET-Scanner-1h  │  │TET-Scanner-4h││
│  │  信号扫描服务    │  │  信号扫描服务    │  │ 信号扫描服务  ││
│  │  (5秒间隔)       │  │  (5秒间隔)       │  │ (5秒间隔)     ││
│  └────────┬────────┘  └────────┬────────┘  └──────┬───────┘│
│           ↓                    ↓                   ↓         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌──────────────┐│
│  │TET-Dashboard-15m│  │TET-Dashboard-1h │  │TET-Dashboard││
│  │  信号展示面板    │  │  信号展示面板    │  │-4h           ││
│  │  (10秒间隔)      │  │  (10秒间隔)      │  │信号展示面板   ││
│  └─────────────────┘  └─────────────────┘  └──────────────┘│
│                                                               │
└─────────────────────────────────────────────────────────────┘
                              ↓
                      所有信号存储到Redis
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      统一API服务                              │
├─────────────────────────────────────────────────────────────┤
│  TET-API  │ 榜单API服务 (端口: 8080)                         │
│           │ 提供跨时间框架查询接口                            │
└─────────────────────────────────────────────────────────────┘
```

### 数据流向

```
币安API → 数据更新服务 → Redis缓存
                              ↓
全局增强数据 ───────────────→ 信号扫描服务 → Redis信号存储
(OI/LIQ/ORDERBOOK)            ↓
                          信号展示面板 (控制台输出)
                              ↓
                          榜单API (HTTP接口)
                              ↓
                          前端/客户端查询
```

### Redis数据库分配

```
Redis DB 0: Open Interest (OI) 数据
  - Key格式: open_interest:{SYMBOL}
  - 数据类型: Sorted Set (时间戳为score)

Redis DB 1: Liquidation (清算) 数据
  - Key格式: liquidation_long:{SYMBOL}
  - Key格式: liquidation_short:{SYMBOL}
  - 数据类型: Sorted Set

Redis DB 2: Orderbook (订单簿) 数据
  - Key格式: orderbook:{SYMBOL}
  - 数据类型: Sorted Set

Redis DB 3: Signal (信号) 数据
  - Key格式: tet:kline:{timeframe}:{SYMBOL}
  - Key格式: tet:signal:{timeframe}:{SYMBOL}
  - 数据类型: String (JSON)
```

---

## ❓ 常见问题

### Q1: 如何选择合适的启动模式？

**A**: 根据你的交易风格选择：

- **日内交易者**：Quick模式（15m + 1h）
  - 快速捕捉短期机会
  - 1h时间框架确认趋势

- **波段交易者**：Full模式（15m + 30m + 1h）
  - 多周期验证，减少假信号
  - 平衡短期和中期

- **长期持仓者**：Custom模式（1h + 4h）或（4h + 1d）
  - 关注大周期趋势
  - 减少噪音干扰

- **策略研究者**：Scanner-only模式
  - 使用历史数据测试
  - 快速验证信号逻辑

---

### Q2: 全局增强数据服务是什么？必须启动吗？

**A**:

**全局增强数据服务**包括：
- **OI服务**：收集Open Interest（持仓量）数据
- **Liquidation服务**：收集强平清算数据
- **Orderbook服务**：收集订单簿深度数据

**是否必须**：
- ✅ **推荐启动**：提供增强版TET指标，信号更准确
- ⚠️ **可不启动**：会回退到标准指标计算（仅使用OHLCV数据）
- 🔴 **不启动的影响**：
  - 无法使用增强情绪指标
  - 无法检测大额清算级联
  - 无法利用订单簿不平衡信号

**启动方式**：
```batch
# 方式1：使用 start_multi_timeframe.bat（自动启动）
start_multi_timeframe.bat

# 方式2：手动启动核心服务（legacy/目录下的crypto存根无需启动）
start "TET-DATA" cmd /c "python services\real_time_data_updater.py --timeframe daily --days 900"
start "TET-SCANNER" cmd /c "python services\fast_scanner.py --timeframe daily --interval 300"
start "TET-API" cmd /c "python -m uvicorn services.frontend_api:app --port 8000"
```

---

### Q3: 服务窗口太多，如何管理？

**A**:

**识别窗口**：
- 窗口标题包含时间框架信息：`TET-Data-15m`、`TET-Scanner-1h`
- 使用 `check_monitoring_status.bat` 查看全局状态

**最小化技巧**：
```batch
# 修改启动脚本，添加 /min 参数（最小化启动）
start /min "TET-Data-15m" cmd /c "..."
```

**使用任务栏分组**：
- Windows会自动将相同程序的窗口分组
- 右键任务栏 → 显示所有TET窗口

---

### Q4: 如何修改服务运行参数？

**A**:

**修改启动脚本中的参数**：

```batch
# 编辑 start_multi_timeframe.bat
# 找到对应行，修改 --interval 参数

# 数据更新间隔（默认90秒）
python services\real_time_data_updater.py --timeframe %tf% --interval 90

# 信号扫描间隔（默认5秒）
python services\fast_scanner.py --timeframe %tf% --interval 5

# 面板刷新间隔（默认10秒）
python services\signal_dashboard.py --timeframe %tf% --interval 10
```

**常用参数**：

| 参数 | 说明 | 默认值 | 推荐范围 |
|------|------|--------|---------|
| `--timeframe` | 时间框架 | 15m | 15m/30m/1h/2h/4h/1d |
| `--interval` | 扫描间隔（秒） | 见上表 | 5-300 |
| `--concurrent` | 并发请求数 | 12 | 8-20 |
| `--max-age` | 数据最大延迟（秒） | 300 | 180-600 |

---

### Q5: 如何查看API返回的数据？

**A**:

**方法1：浏览器查看网页版**
```
http://localhost:8080/leaderboard/html
```

**方法2：API接口查询**
```bash
# 买入信号排行榜（15分钟）
curl http://localhost:8080/leaderboard/buy?timeframe=15m

# 卖出信号排行榜（1小时）
curl http://localhost:8080/leaderboard/sell?timeframe=1h

# 综合排行榜（所有时间框架）
curl http://localhost:8080/leaderboard/all
```

**方法3：使用Postman或Thunder Client**
- 导入API文档：`http://localhost:8080/docs`
- 测试各个接口

**方法4：Python脚本查询**
```python
import requests

# 查询15分钟买入排行
response = requests.get('http://localhost:8080/leaderboard/buy?timeframe=15m')
data = response.json()
print(data)
```

---

### Q6: 服务启动失败怎么办？

**A**:

**常见原因和解决方法**：

1. **端口被占用**
   ```batch
   # 检查8080端口占用
   netstat -ano | findstr :8080

   # 终止占用进程
   taskkill /PID <PID> /F
   ```

2. **Redis未启动**
   ```bash
   # 检查Redis服务
   redis-cli ping
   # 应返回 PONG

   # 启动Redis（Windows）
   redis-server
   ```

3. **Python环境问题**
   ```bash
   # 确认conda环境
   conda activate base

   # 检查依赖
   pip list | grep ccxt
   pip list | grep pandas
   ```

4. **网络代理问题**
   ```bash
   # 检查 .env 文件中的代理配置
   # HTTP_PROXY=http://127.0.0.1:7890
   ```

5. **权限不足**
   ```batch
   # 以管理员身份运行
   # 右键 → 以管理员身份运行
   ```

---

### Q7: 如何备份和恢复配置？

**A**:

**需要备份的文件**：

```
# 核心配置文件
.env                          # 环境变量（API密钥、代理等）
core/config.py                # 交易对列表、Redis配置

# 脚本配置
scripts/start_multi_timeframe.bat
scripts/start_tet_services.bat

# 数据（可选）
# Redis dump.rdb 文件
```

**备份命令**：
```bash
# 创建备份目录
mkdir backup_$(date +%Y%m%d)

# 复制配置文件
cp .env backup_*/
cp core/config.py backup_*/
cp scripts/*.bat backup_*/

# 备份Redis数据
redis-cli SAVE
cp dump.rdb backup_*/
```

**恢复**：
```bash
# 恢复配置文件
cp backup_*/.env ./
cp backup_*/config.py core/
cp backup_*/*.bat scripts/

# 恢复Redis数据
redis-cli SHUTDOWN
cp backup_*/dump.rdb ./
redis-server
```

---

### Q8: 多时间框架的信号如何综合判断？

**A**:

**TET框架推荐的多周期策略**：

1. **趋势对齐策略**
   ```
   大周期（4h/1d）：确认主趋势方向
   中周期（1h）：   寻找趋势内的回调/反弹
   小周期（15m）：  精确入场点

   买入条件示例：
   - 4h趋势向上（Trend > 0.3）
   - 1h出现回调后企稳（Emotion从超卖恢复）
   - 15m出现买入信号（Timing > 1.0）
   ```

2. **共振信号策略**
   ```
   当多个时间框架同时出现同向信号时，强度最大

   强买入信号示例：
   - 15m: BUY信号（Timing > 1.0）
   - 30m: BUY信号（Timing > 1.0）
   - 1h:  BUY信号或持仓中

   → 三重共振，信号可靠性高
   ```

3. **背离警示策略**
   ```
   小周期与大周期方向相反时，需谨慎

   警示示例：
   - 1h: SELL信号（下跌趋势）
   - 15m: BUY信号（短期反弹）

   → 可能是反弹诱多，建议观望或轻仓
   ```

**API查询示例**：
```python
import requests

def get_multi_timeframe_signals(symbol):
    """获取多时间框架信号"""
    timeframes = ['15m', '1h', '4h']
    signals = {}

    for tf in timeframes:
        response = requests.get(
            f'http://localhost:8080/leaderboard/buy?timeframe={tf}'
        )
        data = response.json()

        # 查找指定交易对
        for item in data:
            if item['symbol'] == symbol:
                signals[tf] = {
                    'signal': item['signal_type'],
                    'timing': item['timing_indicator'],
                    'trend': item['trend_score']
                }
                break

    return signals

# 使用示例
signals = get_multi_timeframe_signals('BTC/USDT')
print(signals)
# {
#   '15m': {'signal': 'BUY', 'timing': 1.23, 'trend': 0.45},
#   '1h':  {'signal': 'BUY', 'timing': 0.89, 'trend': 0.52},
#   '4h':  {'signal': 'HOLD', 'timing': 0.12, 'trend': 0.38}
# }
```

---

## 📞 技术支持

### 问题反馈

如果遇到问题，请提供以下信息：

1. **运行环境**
   - 操作系统版本
   - Python版本：`python --version`
   - Redis版本：`redis-server --version`

2. **错误信息**
   - 完整的错误日志
   - 服务窗口输出截图

3. **服务状态**
   ```batch
   # 运行状态检查
   check_monitoring_status.bat

   # 截图结果
   ```

4. **配置信息**
   - 使用的启动脚本
   - 自定义的参数修改

### 日志位置

```
# 服务日志在各自的窗口中显示
# 可以通过重定向保存日志

# 示例：保存日志到文件
python services\fast_scanner.py --timeframe 15m > logs\scanner_15m.log 2>&1
```

---

## 📚 相关文档

- [TET Framework 核心文档](../README.md)
- [API接口文档](http://localhost:8080/docs) (服务运行时访问)
- [配置说明](../core/README.md)

---

## 📝 更新日志

### 2025-01-30
- ✅ 修复 `stop_all_monitoring.bat` - 添加全局服务停止
- ✅ 修复 `check_monitoring_status.bat` - 添加全局服务检查
- ✅ 移除冗余脚本，简化目录结构
- ✅ 创建本README文档

### 2024-09-23
- ✅ 优化 `start_multi_timeframe.bat` - 支持5种启动模式
- ✅ 添加全局增强数据服务支持

---

## ⚖️ 许可证

TET Framework © 2025

---

**Happy Trading! 🚀📈**