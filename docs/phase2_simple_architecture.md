# TET项目简化优化方案 - 专注核心性能提升

## 核心问题
- 50个标的扫描需要2-3分钟（目标：10-20秒）
- 每次重复拉取30天数据，效率低下
- 数据拉取与计算耦合，无法并行优化

## 简化解决方案

### 三个简单脚本

```
┌─────────────────────────┐    ┌─────────────────────────┐    ┌─────────────────────────┐
│  background_data_       │    │    fast_scanner.py      │    │  signal_dashboard.py    │
│     updater.py          │    │                        │    │                        │
│                        │    │                        │    │                        │
│ • 每5分钟后台拉取       │    │ • 从Redis读缓存数据     │    │ • 显示实时信号榜单      │
│ • 增量更新Redis缓存     │────│ • 调用现有核心算法      │────│ • 简单排序和筛选       │
│ • 数据完整性保障        │    │ • 10-20秒完成扫描      │    │ • 命令行界面显示       │
└─────────────────────────┘    └─────────────────────────┘    └─────────────────────────┘
```

### 设计原则
1. **零配置文件** - 所有参数直接在代码中配置
2. **零外部依赖** - 复用现有data_processor和Redis连接
3. **核心算法不变** - 完全保持现有技术指标计算逻辑
4. **专注数据完整性** - 确保Redis中数据的可靠性

## 详细设计

### 1. background_data_updater.py
**核心功能：**
- 定时循环（5分钟间隔）
- 增量拉取最新K线数据存入Redis
- 内置数据完整性检查机制

**数据完整性保障：**
```python
# Redis数据结构（简化）
"tet:kline:{symbol}": {
    "data": pandas_dataframe_json,
    "timestamp": last_update_time,
    "data_range": "2024-01-01 to 2024-01-30"
}

# 数据验证逻辑
1. 检查数据时间戳是否过期（>10分钟）
2. 检查K线数据是否连续（无缺失）
3. 发现问题自动重新拉取对应时间段数据
```

### 2. fast_scanner.py
**核心功能：**
- 从Redis读取所有符号的缓存数据
- 批量调用现有的TrendEmotionTimingFramework
- 结果写回Redis供dashboard使用

**性能优化：**
```python
# 批量处理逻辑
symbols = ["BTC/USDT", "ETH/USDT", ...]  # 50+个符号

for symbol in symbols:
    # 从Redis读取缓存（毫秒级）
    cached_data = redis.get(f"tet:kline:{symbol}")
    
    # 调用现有算法（秒级）
    result = framework.calculate_complete_indicators(cached_data)
    
    # 存储结果
    redis.set(f"tet:signal:{symbol}", result)

# 预期性能：10-20秒完成50个符号
```

### 3. signal_dashboard.py  
**核心功能：**
- 从Redis读取所有信号结果
- 实时排序和筛选（按timing_indicator）
- 简单的命令行界面展示

## 数据完整性核心机制

### Redis数据结构
```
# K线数据缓存
tet:kline:{symbol} → {
    "ohlcv_data": "pandas_json",
    "last_update": "2024-01-15 10:30:00", 
    "data_start": "2023-12-16",
    "data_end": "2024-01-15",
    "is_complete": true
}

# 信号结果缓存  
tet:signal:{symbol} → {
    "anchored_trend": 0.75,
    "emotion_index": -0.3,
    "timing_indicator": 1.05,
    "signal_type": "STRONG_BUY",
    "calculated_at": "2024-01-15 10:35:00"
}
```

### 数据验证机制
```python
def validate_data_integrity(symbol):
    data = redis.get(f"tet:kline:{symbol}")
    
    # 检查1：时间戳是否过期
    if data['last_update'] < now() - 10分钟:
        return False
        
    # 检查2：数据范围是否足够（30天）
    if data['data_end'] - data['data_start'] < 30天:
        return False
        
    # 检查3：数据是否连续
    df = pd.read_json(data['ohlcv_data'])
    if has_missing_periods(df):
        return False
        
    return True

def auto_repair_data(symbol):
    """自动修复缺失或过期的数据"""
    # 重新拉取并更新Redis
    fresh_data = data_processor.fetch_historical_data(symbol, 30)
    store_to_redis(symbol, fresh_data)
```

## 启动和使用

### 启动方式
```bash
# 终端1：启动后台数据更新
python background_data_updater.py

# 终端2：运行快速扫描  
python fast_scanner.py

# 终端3：查看信号面板
python signal_dashboard.py
```

### 兼容性
- 保持原有`real_time_signals.py`完全可用
- 可以随时切换回原有方式
- 渐进式迁移，风险可控

## 预期效果
- **扫描速度**：从2-3分钟降低到10-20秒
- **资源占用**：降低90%的API调用量
- **实时性**：随时查看最新信号榜单
- **可靠性**：数据完整性自动保障

## 实现优先级
1. 先实现`background_data_updater.py` - 建立数据基础
2. 再实现`fast_scanner.py` - 验证性能提升
3. 最后实现`signal_dashboard.py` - 提升用户体验

这个方案专注解决核心性能问题，无复杂配置，确保数据可靠性。