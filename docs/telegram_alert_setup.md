# Telegram告警设置指南

本文档详细介绍如何为TET交易信号监控系统配置Telegram告警功能。

## 目录
- [概述](#概述)
- [创建Telegram Bot](#创建telegram-bot)
- [获取Bot Token](#获取bot-token)
- [获取Chat ID](#获取chat-id)
- [代码配置](#代码配置)
- [使用示例](#使用示例)
- [告警格式](#告警格式)
- [常见问题](#常见问题)
- [双通道告警](#双通道告警)

## 概述

TET系统支持通过Telegram Bot发送强买入/强卖出信号的实时告警。当时机指标超过±1.5时，系统会自动发送格式化的告警消息到指定的Telegram聊天。

**主要特性：**
- 🚀 支持STRONG_BUY和STRONG_SELL信号告警
- 📊 包含完整的技术指标信息
- ⏰ 60秒冷却时间避免告警刷屏
- 💬 支持私聊和群组告警
- 🔄 可与钉钉告警同时使用

## 创建Telegram Bot

### 步骤1：联系BotFather
1. 在Telegram中搜索并打开 [@BotFather](https://t.me/botfather)
2. 发送 `/start` 命令开始对话
3. 发送 `/newbot` 命令创建新的机器人

### 步骤2：设置Bot信息
1. **设置Bot名称**：输入你想要的机器人显示名称
   ```
   例如：TET Trading Signals Bot
   ```

2. **设置Bot用户名**：输入唯一的用户名（必须以bot结尾）
   ```
   例如：tet_trading_signals_bot
   ```

3. **完成创建**：BotFather会返回你的Bot Token

## 获取Bot Token

创建成功后，BotFather会发送类似以下的消息：

```
Done! Congratulations on your new bot. You will find it at t.me/tet_trading_signals_bot. 
You can now add a description, about section and profile picture for your bot, see /help for a list of commands.

Use this token to access the HTTP API:
1234567890:ABCDEFGHijklmnopqrstuvwxyz1234567890

Keep your token secure and store it safely, it can be used by anyone to control your bot.
```

**重要：**
- 复制并保存Token：`1234567890:ABCDEFGHijklmnopqrstuvwxyz1234567890`
- 不要公开分享Token，它相当于Bot的密码

## 获取Chat ID

### 方法1：私聊Bot获取个人Chat ID

1. **搜索你的Bot**：在Telegram中搜索你刚创建的Bot用户名
2. **开始对话**：点击"Start"或发送 `/start` 消息
3. **发送测试消息**：发送任意消息给Bot
4. **获取Chat ID**：访问以下URL（替换YOUR_BOT_TOKEN）
   ```
   https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
   ```
5. **查找Chat ID**：在返回的JSON中找到 `"chat":{"id":XXXXXXXXX}` 部分

### 方法2：群组Chat ID

1. **将Bot添加到群组**：
   - 创建或选择一个群组
   - 添加你的Bot到群组
   - 给Bot管理员权限（可选）

2. **发送消息**：在群组中@你的Bot并发送消息
   ```
   @tet_trading_signals_bot /start
   ```

3. **获取群组Chat ID**：使用与上面相同的getUpdates API
   - 群组Chat ID通常是负数（如：-1001234567890）

### 方法3：使用第三方工具

可以使用 [@userinfobot](https://t.me/userinfobot) 快速获取个人Chat ID：
1. 打开 @userinfobot
2. 发送任意消息
3. Bot会返回你的用户信息，包括Chat ID

## 代码配置

### 基本配置

在创建 `RealTimeSignalMonitor` 实例时传入Telegram参数：

```python
# 只使用Telegram告警
monitor = RealTimeSignalMonitor(
    symbols=['BTC/USDT', 'ETH/USDT'],
    timeframe='15m',
    lookback_days=30,
    telegram_bot_token='1234567890:ABCDEFGHijklmnopqrstuvwxyz1234567890',
    telegram_chat_id='123456789'  # 或 '-1001234567890' 用于群组
)

# 同时使用钉钉和Telegram告警
monitor = RealTimeSignalMonitor(
    symbols=['BTC/USDT', 'ETH/USDT'],
    timeframe='15m',
    lookback_days=30,
    # 钉钉配置
    dingtalk_webhook='https://oapi.dingtalk.com/robot/send?access_token=xxx',
    dingtalk_secret='SEC...', 
    # Telegram配置
    telegram_bot_token='1234567890:ABCDEFGHijklmnopqrstuvwxyz1234567890',
    telegram_chat_id='123456789'
)

# 启动监控
await monitor.monitor_symbols()
```

### 环境变量配置（推荐）

为了安全起见，建议使用环境变量存储敏感信息：

```python
import os

monitor = RealTimeSignalMonitor(
    symbols=['BTC/USDT', 'ETH/USDT'],
    telegram_bot_token=os.getenv('TELEGRAM_BOT_TOKEN'),
    telegram_chat_id=os.getenv('TELEGRAM_CHAT_ID')
)
```

创建 `.env` 文件：
```bash
TELEGRAM_BOT_TOKEN=1234567890:ABCDEFGHijklmnopqrstuvwxyz1234567890
TELEGRAM_CHAT_ID=123456789
```

## 使用示例

### 完整启动脚本

```python
#!/usr/bin/env python3
import asyncio
import os
from real_time_signals import RealTimeSignalMonitor

async def main():
    # 监控的交易对
    symbols = [
        'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'XRP/USDT', 'ADA/USDT'
    ]
    
    # 创建监控器（双通道告警）
    monitor = RealTimeSignalMonitor(
        symbols=symbols,
        timeframe='15m',
        lookback_days=30,
        # Telegram配置
        telegram_bot_token=os.getenv('TELEGRAM_BOT_TOKEN'),
        telegram_chat_id=os.getenv('TELEGRAM_CHAT_ID'),
        # 钉钉配置（可选）
        dingtalk_webhook=os.getenv('DINGTALK_WEBHOOK'),
        dingtalk_secret=os.getenv('DINGTALK_SECRET')
    )
    
    print("🚀 启动TET信号监控...")
    print("📊 Telegram告警已启用")
    
    try:
        await monitor.monitor_symbols()
    except KeyboardInterrupt:
        print("\\n⏹️ 监控已停止")

if __name__ == "__main__":
    asyncio.run(main())
```

## 告警格式

### 强买入信号示例
```
🎯 TET强信号预警 - BTC/USDT

🚀 *STRONG_BUY* 信号
━━━━━━━━━━
*交易对:* BTC/USDT
*当前价格:* $45,234.5678
*时机指标:* 1.750
*信心度:* 87.5%
*时间:* 2024-01-15 14:30:25
━━━━━━━━━━
*解释:* 买入信号: uptrend趋势 + oversold情绪 → 时机指标: 1.750

📊 *TET框架提示:*
- 时机指标 > 1.5: 强买入信号 🚀
- 时机指标 < -1.5: 强卖出信号 
- 建议结合实时行情和风险管理进行操作

⚠️ *风险提示:* 本信号仅供参考，请谨慎决策！
```

### 强卖出信号示例
```
🎯 TET强信号预警 - ETH/USDT

🔻 *STRONG_SELL* 信号
━━━━━━━━━━
*交易对:* ETH/USDT
*当前价格:* $2,456.78
*时机指标:* -1.820
*信心度:* 91.0%
*时间:* 2024-01-15 14:32:10
━━━━━━━━━━
*解释:* 卖出信号: downtrend趋势 + overbought情绪 → 时机指标: -1.820

📊 *TET框架提示:*
- 时机指标 > 1.5: 强买入信号 
- 时机指标 < -1.5: 强卖出信号 🔻
- 建议结合实时行情和风险管理进行操作

⚠️ *风险提示:* 本信号仅供参考，请谨慎决策！
```

## 常见问题

### Q: Bot不发送消息怎么办？
**A:** 检查以下几点：
1. Bot Token是否正确
2. Chat ID是否正确
3. 是否已经与Bot开始对话（发送过/start）
4. 检查日志中是否有错误信息

### Q: 如何验证配置是否正确？
**A:** 可以创建简单的测试脚本：
```python
from real_time_signals import Telegram

# 创建Telegram实例
tg = Telegram('YOUR_BOT_TOKEN', 'YOUR_CHAT_ID')

# 发送测试消息
tg.send('测试标题', ['这是一条测试消息'])
```

### Q: 群组中Bot不响应？
**A:** 确保：
1. Bot已被添加到群组
2. Bot有发送消息的权限
3. 使用正确的群组Chat ID（负数）
4. 群组设置允许Bot发送消息

### Q: 如何停止接收告警？
**A:** 几种方法：
1. 在代码中移除telegram参数
2. 从群组中移除Bot
3. 阻止Bot（私聊场景）

### Q: 告警频率太高怎么办？
**A:** 系统内置60秒冷却时间，可以在代码中调整：
```python
# 在send_telegram_alert方法中修改cooldown参数
self.telegram.send(title, text_lines, cooldown=300)  # 5分钟冷却
```

### Q: 支持哪些消息格式？
**A:** 当前支持Markdown格式，包括：
- *粗体文本*
- `代码文本`
- 链接
- 表情符号

## 双通道告警

系统支持同时使用钉钉和Telegram告警：

### 配置方式
```python
monitor = RealTimeSignalMonitor(
    symbols=['BTC/USDT'],
    # 钉钉配置
    dingtalk_webhook='钉钉Webhook URL',
    dingtalk_secret='钉钉Secret',
    # Telegram配置  
    telegram_bot_token='Telegram Bot Token',
    telegram_chat_id='Telegram Chat ID'
)
```

### 工作机制
- 当出现强信号时，系统会同时发送到钉钉和Telegram
- 两个通道相互独立，一个失败不影响另一个
- 都有独立的60秒冷却时间

### 选择性配置
- **只用钉钉**：只提供dingtalk参数
- **只用Telegram**：只提供telegram参数  
- **双通道**：同时提供两个平台的参数

## 安全建议

1. **保护Token**：
   - 不要将Bot Token提交到代码仓库
   - 使用环境变量或配置文件
   - 定期更新Token

2. **限制权限**：
   - 只给Bot必要的权限
   - 监控Bot的使用情况

3. **网络安全**：
   - 使用HTTPS连接
   - 监控API调用日志

## 技术支持

如遇到问题，请检查：
1. 系统日志文件 `tet_signals.log`
2. Telegram API文档：https://core.telegram.org/bots/api
3. 网络连接是否正常

---

📝 **文档版本**: v1.0  
📅 **更新时间**: 2024-01-15  
🔧 **维护者**: TET开发团队