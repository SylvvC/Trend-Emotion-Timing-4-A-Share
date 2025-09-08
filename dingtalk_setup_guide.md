# 钉钉告警配置指南

## 🚀 快速配置钉钉告警

### 第一步：创建钉钉机器人

1. **打开钉钉群聊**
   - 进入要接收告警的钉钉群
   - 点击群设置 → 智能群助手 → 添加机器人

2. **选择"自定义"机器人**
   - 机器人名称：`TET交易信号预警`
   - 描述：`TET框架强信号实时预警`

3. **安全设置（重要）**
   - ☑️ 推荐：**加签**（最安全）
   - ☑️ 备选：**自定义关键词**：`TET信号` 或 `强信号`
   - ❌ 不推荐：**IP地址段**（限制性强）

4. **获取配置信息**
   ```
   Webhook URL: https://oapi.dingtalk.com/robot/send?access_token=xxxxx
   Secret密钥: SEC1234567890abcdef （仅加签模式）
   ```

### 第二步：启动带告警的监控

#### 基础监控 + 钉钉告警
```bash
python start_monitor.py --symbols default --timeframe 15m --interval 30 \
    --dingtalk-webhook "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN" \
    --dingtalk-secret "YOUR_SECRET"
```

#### 仅Webhook（无加签）
```bash
python start_monitor.py --symbols default --timeframe 15m --interval 30 \
    --dingtalk-webhook "https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN"
```

### 第三步：验证告警功能

监控启动后，当出现**STRONG_BUY**或**STRONG_SELL**信号时，钉钉群会收到如下格式的消息：

---

## 🎯 TET强信号预警 - BTC/USDT

## 🚀 **STRONG_BUY** 信号
---
**交易对:** BTC/USDT  
**当前价格:** $45,234.5678  
**时机指标:** 1.753  
**信心度:** 87.6%  
**时间:** 2024-01-15 14:30:25  
---
**解释:** 买入信号: uptrend趋势 + oversold情绪 → 时机指标: 1.753  

> 📊 **TET框架提示:**  
> - 时机指标 > 1.5: 强买入信号 🚀  
> - 时机指标 < -1.5: 强卖出信号  
> - 建议结合实时行情和风险管理进行操作  

⚠️ **风险提示:** 本信号仅供参考，请谨慎决策！

---

## 📋 告警规则说明

### 触发条件
- ✅ **STRONG_BUY**: 时机指标 > 1.5
- ✅ **STRONG_SELL**: 时机指标 < -1.5
- ❌ **BUY/SELL**: 不发送告警（避免刷屏）
- ❌ **HOLD**: 不发送告警

### 防刷屏机制
- **冷却时间**: 60秒内同一机器人不重复发送
- **智能过滤**: 只发送信号变化时的告警
- **优先级**: 强信号优先，弱信号静默

### 告警内容
1. **基础信息**: 币种、价格、时机指标、信心度
2. **技术解释**: TET框架算法解读
3. **操作建议**: 结合风险管理的提示
4. **风险提醒**: 投资风险警示

## 🔧 高级配置

### 环境变量配置（推荐）
```bash
# 在 ~/.bashrc 或 ~/.zshrc 中添加
export DINGTALK_WEBHOOK="https://oapi.dingtalk.com/robot/send?access_token=xxxxx"
export DINGTALK_SECRET="SECxxxxx"

# 使用环境变量启动
python start_monitor.py --symbols default \
    --dingtalk-webhook "$DINGTALK_WEBHOOK" \
    --dingtalk-secret "$DINGTALK_SECRET"
```

### 多群告警配置
```bash
# 可以启动多个监控进程，发送到不同群
python start_monitor.py --symbols default --dingtalk-webhook "群1_WEBHOOK" &
python start_monitor.py --symbols defi --dingtalk-webhook "群2_WEBHOOK" &
python start_monitor.py --symbols layer1 --dingtalk-webhook "群3_WEBHOOK" &
```

### 配置文件方式
创建 `dingtalk_config.json`:
```json
{
    "webhook": "https://oapi.dingtalk.com/robot/send?access_token=xxxxx",
    "secret": "SECxxxxx",
    "cooldown": 60
}
```

## 🛡️ 安全注意事项

1. **保护Webhook URL**: 
   - 不要在公开代码中提交Webhook URL
   - 使用环境变量或配置文件存储

2. **Secret密钥安全**:
   - 启用加签验证提高安全性
   - 定期更换Secret密钥

3. **权限管理**:
   - 机器人只有发送消息权限
   - 无法读取群聊历史消息

4. **限流说明**:
   - 钉钉机器人每分钟最多20条消息
   - 系统已内置60秒防刷屏机制

## 🎯 实际使用场景

### 场景1：日内交易告警
```bash
# 15分钟级别，快速响应
python start_monitor.py --symbols default --timeframe 15m --interval 30 \
    --dingtalk-webhook "$WEBHOOK" --dingtalk-secret "$SECRET"
```

### 场景2：波段交易告警  
```bash
# 1小时级别，中期信号
python start_monitor.py --symbols default --timeframe 1h --interval 300 \
    --dingtalk-webhook "$WEBHOOK" --dingtalk-secret "$SECRET"
```

### 场景3：投资组合监控
```bash
# 监控不同板块，发送到不同群
python start_monitor.py --symbols default --dingtalk-webhook "$主流币群" &
python start_monitor.py --symbols defi --dingtalk-webhook "$DeFi群" &
python start_monitor.py --symbols layer1 --dingtalk-webhook "$公链群" &
```

## 📱 手机端体验

- **即时推送**: 钉钉消息即时推送到手机
- **离线可达**: 即使不在电脑前也能收到告警
- **群组讨论**: 团队可以在群里讨论信号
- **历史记录**: 钉钉保存所有告警历史

## 🔍 故障排查

### 常见问题

1. **告警不发送**:
   ```bash
   # 检查Webhook URL是否正确
   curl -X POST "$DINGTALK_WEBHOOK" \
        -H 'Content-Type: application/json' \
        -d '{"msgtype":"text","text":{"content":"测试消息"}}'
   ```

2. **加签验证失败**:
   ```bash
   # 确保Secret密钥正确，且URL格式正确
   # 检查系统时间是否准确（加签对时间敏感）
   ```

3. **消息被限流**:
   ```bash
   # 钉钉限制：每分钟最多20条消息
   # 增加监控间隔时间：--interval 60
   ```

### 日志排查
```bash
# 查看详细日志
tail -f tet_signals.log | grep -i dingtalk
```

这样配置后，您就能在第一时间收到TET框架识别的强信号告警，把握最佳交易时机！