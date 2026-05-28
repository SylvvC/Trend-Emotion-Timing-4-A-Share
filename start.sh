#!/usr/bin/env bash
# TET A股量化交易辅助系统 — 一键启动脚本
# 用法：bash start.sh [--no-frontend]
set -euo pipefail

# ── 颜色 ─────────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# ── Python 解释器 ─────────────────────────────────────────────────────────────
if [ -f ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
elif command -v python3 &>/dev/null; then
    PYTHON="python3"
else
    echo -e "${RED}[ERROR] Python not found${NC}"; exit 1
fi

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}  TET A股量化交易辅助系统${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# ── 依赖检查 ──────────────────────────────────────────────────────────────────
echo -e "\n${YELLOW}[1/5] 检查依赖...${NC}"
$PYTHON -c "import akshare, fastapi, uvicorn, redis, aiolimiter" 2>/dev/null || {
    echo -e "${YELLOW}  安装依赖中...${NC}"
    $PYTHON -m pip install -r requirements.txt -q
}
echo -e "${GREEN}  ✓ 依赖就绪${NC}"

# ── Redis 检查 ────────────────────────────────────────────────────────────────
echo -e "\n${YELLOW}[2/5] 检查 Redis...${NC}"
REDIS_PORT="${REDIS_PORT:-6388}"
if redis-cli -p "$REDIS_PORT" ping &>/dev/null; then
    echo -e "${GREEN}  ✓ Redis 运行中 (端口 $REDIS_PORT)${NC}"
else
    echo -e "${RED}  ✗ Redis 未运行。请先启动 Redis：${NC}"
    echo -e "      redis-server --port $REDIS_PORT --daemonize yes"
    exit 1
fi

# ── 日志目录 ──────────────────────────────────────────────────────────────────
mkdir -p logs

# ── 进程管理 ──────────────────────────────────────────────────────────────────
PIDS=()
cleanup() {
    echo -e "\n${YELLOW}停止所有服务...${NC}"
    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null && echo "  已停止 PID $pid"
    done
    exit 0
}
trap cleanup INT TERM

# ── 启动 real_time_data_updater ───────────────────────────────────────────────
echo -e "\n${YELLOW}[3/5] 启动数据更新服务 (real_time_data_updater)...${NC}"
$PYTHON services/real_time_data_updater.py \
    --timeframe daily \
    --days 900 \
    > logs/data_updater.log 2>&1 &
PIDS+=($!)
echo -e "${GREEN}  ✓ 数据更新服务 PID: ${PIDS[-1]} | 日志: logs/data_updater.log${NC}"
sleep 2

# ── 启动 fast_scanner ─────────────────────────────────────────────────────────
echo -e "\n${YELLOW}[4/5] 启动信号扫描服务 (fast_scanner)...${NC}"
$PYTHON services/fast_scanner.py \
    --timeframe daily \
    --interval 300 \
    > logs/fast_scanner.log 2>&1 &
PIDS+=($!)
echo -e "${GREEN}  ✓ 信号扫描服务 PID: ${PIDS[-1]} | 日志: logs/fast_scanner.log${NC}"
sleep 2

# ── 启动 frontend_api ─────────────────────────────────────────────────────────
echo -e "\n${YELLOW}[5/5] 启动后端 API (frontend_api, 端口 8000)...${NC}"
$PYTHON -m uvicorn services.frontend_api:app \
    --host 0.0.0.0 \
    --port 8000 \
    --log-level warning \
    > logs/frontend_api.log 2>&1 &
PIDS+=($!)
echo -e "${GREEN}  ✓ 后端 API PID: ${PIDS[-1]} | 日志: logs/frontend_api.log${NC}"
sleep 2

# ── 可选：启动前端 ────────────────────────────────────────────────────────────
if [[ "${1:-}" != "--no-frontend" ]] && [ -f "frontend/package.json" ]; then
    echo -e "\n${CYAN}  启动前端 React 开发服务器 (端口 5173)...${NC}"
    (cd frontend && npm run dev -- --host 0.0.0.0 > ../logs/frontend.log 2>&1) &
    PIDS+=($!)
    echo -e "${GREEN}  ✓ 前端 PID: ${PIDS[-1]} | 日志: logs/frontend.log${NC}"
fi

echo -e "\n${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}  系统已启动！${NC}"
echo -e "${CYAN}  后端 API:    http://localhost:8000/docs${NC}"
echo -e "${CYAN}  API文档:     http://localhost:8000/api/leaderboard/buy${NC}"
echo -e "${CYAN}  前端界面:    http://localhost:5173${NC}"
echo -e "${CYAN}  日志目录:    ./logs/${NC}"
echo -e "${CYAN}  按 Ctrl+C 停止所有服务${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"

# ── 等待并监控 ────────────────────────────────────────────────────────────────
wait
