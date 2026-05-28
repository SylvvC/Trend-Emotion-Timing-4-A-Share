# 详细安装指南 / Detailed Installation Guide

本文档提供详细的安装步骤和故障排除指南。

*This document provides detailed installation steps and troubleshooting guides.*

## 📋 目录 / Table of Contents

- [系统要求](#系统要求--system-requirements)
- [Windows 安装](#windows-安装)
- [Linux/Mac 安装](#linuxmac-安装)
- [Docker 安装](#docker-安装)
- [验证安装](#验证安装--verify-installation)
- [常见问题](#常见问题--troubleshooting)

## 系统要求 / System Requirements

### 最低配置 / Minimum Requirements
- **CPU**: 2 cores, 2.0 GHz
- **RAM**: 4 GB
- **Disk**: 10 GB free space
- **Network**: Stable internet connection

### 推荐配置 / Recommended Requirements
- **CPU**: 4 cores, 3.0 GHz
- **RAM**: 8 GB or more
- **Disk**: 20 GB SSD
- **Network**: Low latency connection (<100ms to Binance)

## Windows 安装

### 1. 安装 Python

下载并安装 Python 3.8 或更高版本：
https://www.python.org/downloads/

```powershell
# 验证安装
python --version
pip --version
```

### 2. 安装 Redis

**选项 A: 使用 WSL (推荐)**

```powershell
# 启用 WSL
wsl --install

# 在 WSL 中安装 Redis
wsl
sudo apt update
sudo apt install redis-server
redis-server --port 6388 &
```

**选项 B: Redis for Windows**

下载并安装：https://github.com/microsoftarchive/redis/releases

```powershell
# 启动 Redis
redis-server --port 6388
```

### 3. 安装 Node.js

下载并安装 Node.js 16+：
https://nodejs.org/

```powershell
# 验证安装
node --version
npm --version
```

### 4. 克隆并设置项目

```powershell
# 克隆仓库
git clone https://github.com/yourusername/trend_emotion_timing.git
cd trend_emotion_timing

# 安装 Python 依赖
pip install -r requirements.txt

# 配置环境变量
copy .env.example .env
notepad .env  # 编辑配置

# 安装前端依赖
cd frontend
npm install
cd ..
```

### 5. 启动服务

```powershell
# 启动后端服务
scripts\start_multi_timeframe.bat

# 新终端窗口 - 启动前端
cd frontend
npm run dev
```

## Linux/Mac 安装

### 1. 安装依赖

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y python3 python3-pip redis-server nodejs npm git
```

**macOS (使用 Homebrew):**
```bash
brew install python redis node git
```

### 2. 克隆并设置项目

```bash
# 克隆仓库
git clone https://github.com/yourusername/trend_emotion_timing.git
cd trend_emotion_timing

# 创建虚拟环境 (推荐)
python3 -m venv venv
source venv/bin/activate  # Linux/Mac

# 安装 Python 依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
nano .env  # 或使用你喜欢的编辑器

# 安装前端依赖
cd frontend
npm install
cd ..
```

### 3. 启动 Redis

```bash
# 启动 Redis
redis-server --port 6388 --daemonize yes

# 验证 Redis
redis-cli -p 6388 ping
# 应返回: PONG
```

### 4. 启动服务

```bash
# 推荐：一键启动所有服务
bash start.sh

# 或手动逐个启动
python services/real_time_data_updater.py --timeframe daily --days 900 &
python services/fast_scanner.py --timeframe daily --interval 300 &
python -m uvicorn services.frontend_api:app --port 8000 &

# 启动前端
cd frontend
npm run dev
```

> `services/legacy/` 目录下的 oi/liquidation/funding/orderbook 服务是 crypto 时代的存根，A股版本中已禁用，无需启动。

## Docker 安装

### 使用 Docker Compose (最简单)

```bash
# 克隆仓库
git clone https://github.com/yourusername/trend_emotion_timing.git
cd trend_emotion_timing

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 手动 Docker 构建

```bash
# 构建后端镜像
docker build -t tet-backend:latest -f Dockerfile.backend .

# 构建前端镜像
docker build -t tet-frontend:latest -f Dockerfile.frontend ./frontend

# 启动 Redis
docker run -d --name redis -p 6388:6388 redis:alpine redis-server --port 6388

# 启动后端
docker run -d --name tet-backend \
  --link redis:redis \
  -v $(pwd)/.env:/app/.env \
  -p 8000:8000 \
  tet-backend:latest

# 启动前端
docker run -d --name tet-frontend \
  -p 5173:5173 \
  tet-frontend:latest
```

## 验证安装 / Verify Installation

### 1. 检查后端服务

```bash
# 检查 API 健康状态
curl http://localhost:8000/health

# 应返回: {"status": "healthy"}

# 检查 Redis 连接
curl http://localhost:8000/api/status

# 查看实时信号
curl http://localhost:8000/api/signals
```

### 2. 检查前端

访问 `http://localhost:5173`

你应该看到：
- Dashboard 显示实时数据
- 信号列表
- TET 图表

### 3. 运行测试

```bash
# Python 测试
pytest tests/ -v

# 前端测试
cd frontend
npm test
```

## 常见问题 / Troubleshooting

### 问题 1: Redis 连接失败

**错误**: `ConnectionError: Error connecting to Redis`

**解决方案**:
```bash
# 检查 Redis 是否运行
redis-cli -p 6388 ping

# 如果没有响应，启动 Redis
redis-server --port 6388

# 检查端口是否被占用
netstat -an | grep 6388  # Linux/Mac
netstat -an | findstr 6388  # Windows
```

### 问题 2: Binance API 错误

**错误**: `Exchange returned error: Invalid API-key`

**解决方案**:
1. 检查 `.env` 文件中的 API 密钥是否正确
2. 确保 API 密钥有正确的权限（读取权限）
3. 检查 IP 白名单设置

```bash
# 测试 API 连接
python -c "
import ccxt
exchange = ccxt.binance({
    'apiKey': 'YOUR_API_KEY',
    'secret': 'YOUR_SECRET'
})
print(exchange.fetch_balance())
"
```

### 问题 3: 前端无法连接后端

**错误**: `Network Error` 或 `CORS Error`

**解决方案**:
1. 确保后端 API 正在运行 (`http://localhost:8000`)
2. 检查前端配置文件 `frontend/src/config.ts`
3. 清除浏览器缓存

```bash
# 检查后端 API
curl http://localhost:8000/health

# 重启前端
cd frontend
npm run dev
```

### 问题 4: 性能问题 / 慢速扫描

**症状**: 信号扫描超过 5 分钟

**解决方案**:
1. 减少监控的交易对数量
2. 增加扫描间隔
3. 使用更强大的硬件

```bash
# 编辑 .env 文件
SCAN_INTERVAL=60  # 从 30 秒增加到 60 秒

# 减少监控的交易对
# 编辑 core/config.py 中的 DEFAULT_SYMBOLS
```

### 问题 5: 历史数据下载缓慢

**症状**: `fetch_ohlcv` 非常慢

**解决方案**:
1. 使用代理服务器（如果在中国大陆）
2. 减少 `LOOKBACK_DAYS`
3. 使用缓存的历史数据

```python
# 设置代理
export HTTP_PROXY=http://localhost:7890
export HTTPS_PROXY=http://localhost:7890

# 或在 .env 文件中配置
HTTP_PROXY=http://localhost:7890
HTTPS_PROXY=http://localhost:7890
```

### 问题 6: 内存不足

**错误**: `MemoryError` 或系统变慢

**解决方案**:
1. 关闭其他应用程序
2. 减少监控的交易对数量
3. 增加系统内存
4. 使用分批处理

```python
# 在 fast_scanner.py 中使用分批处理
BATCH_SIZE = 10  # 每批处理 10 个交易对
```

## 🔧 开发环境设置

如果你想参与开发：

```bash
# 安装开发依赖
pip install -r requirements-dev.txt

# 安装 pre-commit hooks
pre-commit install

# 运行代码检查
flake8 core/ services/ analysis/
mypy core/ services/

# 运行测试并生成覆盖率报告
pytest --cov=core --cov=services tests/
```

## 📚 下一步

安装完成后，查看以下文档：

- [使用指南](../README.md#使用指南)
- [API 文档](API.md)
- [配置说明](CONFIGURATION.md)
- [贡献指南](../CONTRIBUTING.md)

## 💬 获取帮助

如果遇到本文档未涵盖的问题：

- 查看 [GitHub Issues](https://github.com/yourusername/trend_emotion_timing/issues)
- 创建新 Issue 并提供详细信息
- 加入讨论组（如果有）

---

**祝你使用愉快！/ Happy Trading! 🚀**
