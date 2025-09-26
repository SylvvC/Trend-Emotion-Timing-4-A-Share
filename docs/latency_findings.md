# 延迟分析结论（临时记录）

本文件整理当前代码与服务中的信号、显示、榜单、消息发送与开单的价格与时间相关延迟来源，供后续定位与优化参考。

## 信号价格与时间来源
- 信号价格取自最新K线的收盘价（services/real_time_signals.py:353、services/fast_scanner.py:1245）。
- 信号包含两类时间：
  - K线时间（数据索引时间，services/real_time_signals.py:352）。
  - 计算时间 `calculated_at`（生成信号时刻，services/fast_scanner.py:1288、services/real_time_signals.py:616）。
- 两类时间可能不一致，导致“看起来有的及时、有的滞后”。

## 缓存与扫描周期
- 扫描器默认扫描间隔 `scan_interval = 60` 秒（services/fast_scanner.py:329），可通过 `--interval` 修改。
- 预处理缓存 `cache_ttl = 300` 秒（services/fast_scanner.py:342），5分钟内可复用旧数据。
- K线数据 Redis 缓存 TTL 1800 秒，且300秒内优先使用缓存（services/real_time_signals.py:476、services/real_time_signals.py:524）。
- 以上会造成信号生成的时间窗口延迟（0–6分钟不等）。

## 榜单（leaderboard_api）
- 榜单从 Redis ZSET 读取排序与分数（services/leaderboard_api.py:99）。
- 每个条目再次读取对应 `tet:signal:{timeframe}:{symbol}` 详情（services/leaderboard_api.py:107）。
- 展示价格来自信号生成时的 `price`（收盘价，services/leaderboard_api.py:123），时间显示用 `calculated_at`（services/leaderboard_api.py:125）。
- 榜单本身接近实时，但受信号生成延迟影响。

## 信号显示（dashboard）
- 通过 `tet:leaderboard:{tf}:all` 获取符号，再读每个 `tet:signal:{tf}:{symbol}`（services/signal_dashboard.py:158）。
- 显示价格使用 `signal_data['price']`（services/signal_dashboard.py:247）。
- 显示时间使用 `signal_data['calculated_at']`（services/signal_dashboard.py:264）；也有将 `signal['timestamp']`（K线时间）转本地时间的逻辑（services/signal_dashboard.py:289）。
- 因混用两类时间，观感可能不一致。

## 消息发送（Telegram/DingTalk）
- 价格取自信号的 `price`；发送走网络，一般 1–3 秒增加（services/real_time_signals.py:803）。
- 发送有冷却（`cooldown=60`），近一分钟内重复信号可能被抑制，表现为“延迟或未发送”。

## 开单与成交（FuturesTrader）
- 默认优先限价单（core/futures_trader.py:169），随后轮询订单状态并可能取消重试（core/futures_trader.py:465、core/futures_trader.py:477）。
- 回退到市价单时通常快速成交（core/futures_trader.py:490）。
- 记录的入场价为成交均价 `order['average']`（core/futures_trader.py:498），可能与信号价不同。
- 限价策略引入排队/等待导致开单/成交时间滞后（秒到分钟不等）。

## 典型延迟范围（经验）
- 信号生成：扫描周期（0–60秒）+ 预处理缓存（0–300秒）+ 时间框架收盘对齐（取决于 15m/30m 等）。
- 榜单与显示：Redis读取近实时，但受上述信号生成延迟影响；额外 0–2 秒。
- 消息发送：网络与冷却机制 0–3 秒；冷却抑制可能让人感觉延迟。
- 开单与成交：限价等待/回退至市价 1 秒到数分钟；成交价为实际成交价，非信号价。

## 原因总结
- 多时间框架（主/确认/背景）计算与过滤增加路径复杂度与缓存复用可能性。
- 不同时间字段（K线时间 vs 计算时间）混用导致显示体验不一致。
- 扫描间隔与缓存TTL在低波动或非收盘时段造成陈旧数据窗口。
- 限价下单机制引入等待与成交确认滞后。

## 建议与核对方法（供后续调整）
- 对比 `signal['timestamp']` 与 `calculated_at` 差值，衡量生成延迟。
- 适当调低 `scan_interval` 与 `cache_ttl`，或在K线收盘事件强制刷新。
- 显示统一采用 `calculated_at` 并明确标注；如需更实时显示，可叠加 ticker 流价格（core/config.py:35）。
- 若追求即时成交，考虑禁用限价优先或缩短限价等待窗口。

（以上结论基于当前实现的代码路径与日志语句，作为阶段性记录。）
