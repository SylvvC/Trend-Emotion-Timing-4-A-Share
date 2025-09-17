"""
TET Framework Signal Leaderboard API
基于FastAPI的信号榜单接口

提供以下功能：
- 查看买入信号榜单
- 查看卖出信号榜单
- 查看全部信号榜单
- 清除榜单数据
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# 添加src路径以导入配置
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

try:
    from config import signal_db
except ImportError:
    # 如果导入失败，使用默认配置
    signal_db = 'redis://localhost:6379/2'

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="TET信号榜单API",
    description="Trend-Emotion-Timing框架信号排行榜接口",
    version="1.0.0"
)

# 添加CORS支持
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Redis连接池
redis_client = None

@app.on_event("startup")
async def startup_event():
    """启动时初始化Redis连接"""
    global redis_client
    try:
        redis_client = await redis.from_url(signal_db)
        logger.info("Redis连接初始化成功")
    except Exception as e:
        logger.error(f"Redis连接失败: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """关闭时清理Redis连接"""
    global redis_client
    if redis_client:
        await redis_client.close()
        logger.info("Redis连接已关闭")

async def get_leaderboard_data(leaderboard_key: str, limit: int = 50, timeframe: str = "15m") -> List[Dict]:
    """
    从Redis获取榜单数据

    Args:
        leaderboard_key: Redis键名
        limit: 返回记录数限制
        timeframe: 时间框架

    Returns:
        榜单数据列表
    """
    try:
        # 获取排序集合数据（从高到低）
        raw_data = await redis_client.zrevrange(
            leaderboard_key, 0, limit - 1, withscores=True
        )

        leaderboard = []
        for i, (symbol, score) in enumerate(raw_data):
            symbol_str = symbol.decode('utf-8') if isinstance(symbol, bytes) else str(symbol)

            # 获取该交易对的详细信号数据
            signal_key = f"tet:signal:{timeframe}:{symbol_str.replace('/', '_')}"
            signal_data = await redis_client.get(signal_key)

            signal_info = {}
            if signal_data:
                try:
                    signal_info = json.loads(signal_data)
                except json.JSONDecodeError:
                    pass

            leaderboard.append({
                "rank": i + 1,
                "symbol": symbol_str,
                "score": float(score),
                "signal_type": signal_info.get("signal_type", "UNKNOWN"),
                "confidence": signal_info.get("confidence", 0),
                "price": signal_info.get("price", 0),
                "explanation": signal_info.get("explanation", ""),
                "updated_at": signal_info.get("calculated_at", "")
            })

        return leaderboard

    except Exception as e:
        logger.error(f"获取榜单数据失败: {e}")
        return []

@app.get("/")
async def root():
    """根路径 - 返回API信息"""
    return {
        "service": "TET信号榜单API",
        "version": "2.0.0",
        "features": [
            "支持多时间框架 (15m, 1h, 4h, 1d)",
            "按时间框架分类存储信号",
            "支持时间框架过滤查询"
        ],
        "endpoints": {
            "买入榜单": "/leaderboard/buy?timeframe=15m",
            "卖出榜单": "/leaderboard/sell?timeframe=15m",
            "全部榜单": "/leaderboard/all?timeframe=15m",
            "可用时间框架": "/leaderboard/timeframes",
            "榜单统计": "/leaderboard/stats",
            "清除榜单": "/leaderboard/clear?timeframe=15m",
            "HTML页面": "/leaderboard/html?refresh=30",
            "API文档": "/docs"
        },
        "example_usage": {
            "获取15分钟买入榜单": "/leaderboard/buy?timeframe=15m&limit=20",
            "获取1小时全部榜单": "/leaderboard/all?timeframe=1h&limit=50",
            "清除4小时榜单": "/leaderboard/clear?timeframe=4h",
            "30秒自动刷新页面": "/leaderboard/html?refresh=30",
            "10秒自动刷新页面": "/leaderboard/html?refresh=10"
        }
    }

@app.get("/leaderboard/timeframes")
async def get_available_timeframes():
    """
    获取可用的时间框架列表

    Returns:
        可用时间框架列表
    """
    try:
        # 获取所有榜单键
        pattern = "tet:leaderboard:*"
        keys = await redis_client.keys(pattern)

        timeframes = set()
        for key in keys:
            key_str = key.decode('utf-8') if isinstance(key, bytes) else key
            # 解析键名: tet:leaderboard:{timeframe}:{type}
            parts = key_str.split(':')
            if len(parts) >= 4:
                timeframes.add(parts[2])

        return {
            "success": True,
            "timeframes": sorted(list(timeframes)),
            "count": len(timeframes),
            "checked_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取时间框架列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取时间框架列表失败: {str(e)}")

@app.get("/leaderboard/buy")
async def get_buy_leaderboard(
    limit: int = Query(50, ge=1, le=100),
    timeframe: str = Query("15m", description="时间框架 (15m, 1h, 4h, 1d)")
):
    """
    获取买入信号榜单

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (15m, 1h, 4h, 1d)

    Returns:
        买入信号排行榜
    """
    try:
        leaderboard_key = f"tet:leaderboard:{timeframe}:buy"
        leaderboard = await get_leaderboard_data(leaderboard_key, limit, timeframe)

        return {
            "success": True,
            "type": "buy",
            "timeframe": timeframe,
            "count": len(leaderboard),
            "limit": limit,
            "data": leaderboard,
            "updated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取买入榜单失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取买入榜单失败: {str(e)}")

@app.get("/leaderboard/sell")
async def get_sell_leaderboard(
    limit: int = Query(50, ge=1, le=100),
    timeframe: str = Query("15m", description="时间框架 (15m, 1h, 4h, 1d)")
):
    """
    获取卖出信号榜单

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (15m, 1h, 4h, 1d)

    Returns:
        卖出信号排行榜
    """
    try:
        leaderboard_key = f"tet:leaderboard:{timeframe}:sell"
        leaderboard = await get_leaderboard_data(leaderboard_key, limit, timeframe)

        return {
            "success": True,
            "type": "sell",
            "timeframe": timeframe,
            "count": len(leaderboard),
            "limit": limit,
            "data": leaderboard,
            "updated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取卖出榜单失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取卖出榜单失败: {str(e)}")

@app.get("/leaderboard/all")
async def get_all_leaderboard(
    limit: int = Query(50, ge=1, le=100),
    timeframe: str = Query("15m", description="时间框架 (15m, 1h, 4h, 1d)")
):
    """
    获取全部信号榜单（按信号强度排序）

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (15m, 1h, 4h, 1d)

    Returns:
        全部信号排行榜
    """
    try:
        leaderboard_key = f"tet:leaderboard:{timeframe}:all"
        leaderboard = await get_leaderboard_data(leaderboard_key, limit, timeframe)

        return {
            "success": True,
            "type": "all",
            "timeframe": timeframe,
            "count": len(leaderboard),
            "limit": limit,
            "data": leaderboard,
            "updated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取全部榜单失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取全部榜单失败: {str(e)}")

@app.delete("/leaderboard/clear")
async def clear_leaderboards(
    timeframe: str = Query(None, description="时间框架 (留空清除所有)")
):
    """
    清除榜单数据

    Args:
        timeframe: 时间框架，留空则清除所有时间框架的榜单

    Returns:
        清除操作结果
    """
    try:
        if timeframe:
            # 清除指定时间框架的榜单
            leaderboard_keys = [
                f"tet:leaderboard:{timeframe}:buy",
                f"tet:leaderboard:{timeframe}:sell",
                f"tet:leaderboard:{timeframe}:all"
            ]
        else:
            # 清除所有时间框架的榜单
            pattern = "tet:leaderboard:*"
            keys = await redis_client.keys(pattern)
            leaderboard_keys = [key.decode('utf-8') if isinstance(key, bytes) else key for key in keys]

        deleted_count = 0
        for key in leaderboard_keys:
            result = await redis_client.delete(key)
            if result > 0:
                deleted_count += 1
                logger.info(f"已清除榜单: {key}")

        return {
            "success": True,
            "message": f"成功清除 {deleted_count} 个榜单",
            "timeframe": timeframe or "all",
            "cleared_keys": leaderboard_keys,
            "cleared_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"清除榜单失败: {e}")
        raise HTTPException(status_code=500, detail=f"清除榜单失败: {str(e)}")

@app.get("/leaderboard/stats")
async def get_leaderboard_stats():
    """
    获取榜单统计信息

    Returns:
        榜单统计数据
    """
    try:
        # 获取所有榜单键
        pattern = "tet:leaderboard:*"
        keys = await redis_client.keys(pattern)

        stats_by_timeframe = {}
        all_timeframes = set()

        for key in keys:
            key_str = key.decode('utf-8') if isinstance(key, bytes) else key

            # 解析键名: tet:leaderboard:{timeframe}:{type}
            parts = key_str.split(':')
            if len(parts) >= 4:
                timeframe = parts[2]
                leaderboard_type = parts[3]

                all_timeframes.add(timeframe)

                if timeframe not in stats_by_timeframe:
                    stats_by_timeframe[timeframe] = {}

                count = await redis_client.zcard(key_str)
                ttl = await redis_client.ttl(key_str)

                stats_by_timeframe[timeframe][leaderboard_type] = {
                    "count": count,
                    "ttl_seconds": ttl if ttl > 0 else None
                }

        return {
            "success": True,
            "timeframes": list(all_timeframes),
            "stats_by_timeframe": stats_by_timeframe,
            "total_keys": len(keys),
            "checked_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取榜单统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取榜单统计失败: {str(e)}")

@app.get("/leaderboard/html", response_class=HTMLResponse)
async def get_leaderboard_html(
    refresh: int = Query(30, ge=5, le=300, description="自动刷新间隔(秒, 5-300)")
):
    """
    返回多时间框架的HTML页面显示榜单
    """
    try:
        # 获取所有可用的时间框架
        timeframes_response = await get_available_timeframes()
        available_timeframes = sorted(timeframes_response.get("timeframes", ["15m"]))

        # 为每个时间框架获取榜单数据
        all_timeframe_data = {}
        for timeframe in available_timeframes:
            buy_data = await get_leaderboard_data(f"tet:leaderboard:{timeframe}:buy", 15, timeframe)
            sell_data = await get_leaderboard_data(f"tet:leaderboard:{timeframe}:sell", 15, timeframe)
            all_data = await get_leaderboard_data(f"tet:leaderboard:{timeframe}:all", 20, timeframe)

            all_timeframe_data[timeframe] = {
                "buy": buy_data,
                "sell": sell_data,
                "all": all_data
            }

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>TET多时间框架信号榜单 - 自动刷新</title>
            <meta charset="utf-8">
            <style>
                @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

                body {{
                    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    margin: 20px;
                    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
                    min-height: 100vh;
                    color: #2d3748;
                    line-height: 1.6;
                }}
                .container {{ max-width: 1400px; margin: 0 auto; }}
                h1 {{
                    color: #1a202c;
                    text-align: center;
                    font-weight: 700;
                    font-size: 2.5em;
                    margin-bottom: 30px;
                    text-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }}

                /* 控制面板样式 */
                .control-panel {{
                    background: rgba(255, 255, 255, 0.95);
                    backdrop-filter: blur(10px);
                    padding: 20px;
                    border-radius: 16px;
                    margin: 20px 0;
                    text-align: center;
                    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                    border: 1px solid rgba(255,255,255,0.2);
                }}
                .control-panel label {{ margin: 0 15px; font-weight: 500; color: #4a5568; }}
                .control-panel select, .control-panel input {{
                    padding: 8px 12px;
                    margin: 0 8px;
                    border: 2px solid #e2e8f0;
                    border-radius: 8px;
                    background: white;
                    font-family: inherit;
                    transition: all 0.2s ease;
                }}
                .control-panel select:focus, .control-panel input:focus {{
                    outline: none;
                    border-color: #007bff;
                    box-shadow: 0 0 0 3px rgba(0,123,255,0.1);
                }}
                .status-indicator {{ display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; }}
                .status-active {{ background: linear-gradient(45deg, #38a169, #48bb78); }}
                .status-paused {{ background: linear-gradient(45deg, #ed8936, #f6ad55); }}
                .countdown {{ font-weight: 600; color: #007bff; }}
                .refresh-btn {{
                    background: linear-gradient(45deg, #007bff, #0056b3);
                    color: white;
                    border: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    cursor: pointer;
                    margin: 10px;
                    font-weight: 500;
                    transition: all 0.2s ease;
                    box-shadow: 0 4px 12px rgba(0,123,255,0.3);
                }}
                .refresh-btn:hover {{ transform: translateY(-1px); box-shadow: 0 6px 16px rgba(0,123,255,0.4); }}
                .clear-btn {{
                    background: linear-gradient(45deg, #e53e3e, #c53030);
                    color: white;
                    border: none;
                    padding: 12px 24px;
                    border-radius: 8px;
                    cursor: pointer;
                    margin: 10px;
                    font-weight: 500;
                    transition: all 0.2s ease;
                    box-shadow: 0 4px 12px rgba(229,62,62,0.3);
                }}
                .clear-btn:hover {{ transform: translateY(-1px); box-shadow: 0 6px 16px rgba(229,62,62,0.4); }}

                /* 信号类型区域样式 */
                .signal-section {{
                    background: rgba(255, 255, 255, 0.95);
                    backdrop-filter: blur(10px);
                    border-radius: 16px;
                    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                    margin: 30px 0;
                    border: 1px solid rgba(255,255,255,0.2);
                    overflow: hidden;
                }}
                .signal-section-title {{
                    background: linear-gradient(135deg, rgba(248,250,252,0.8), rgba(237,242,247,0.8));
                    padding: 20px 24px;
                    font-size: 1.3em;
                    font-weight: 600;
                    margin: 0;
                    border-bottom: 1px solid rgba(226,232,240,0.5);
                    letter-spacing: 0.5px;
                }}
                .signal-section-title.buy {{
                    color: #2f855a;
                    background: linear-gradient(135deg, rgba(240,253,244,0.8), rgba(220,252,231,0.8));
                }}
                .signal-section-title.sell {{
                    color: #c53030;
                    background: linear-gradient(135deg, rgba(254,242,242,0.8), rgba(252,226,226,0.8));
                }}
                .signal-section-title.all {{
                    color: #4a5568;
                    background: linear-gradient(135deg, rgba(247,250,252,0.8), rgba(237,242,247,0.8));
                }}

                /* TAB导航样式 */
                .tab-navigation {{
                    display: flex;
                    background: linear-gradient(135deg, #f7fafc, #edf2f7);
                    overflow: hidden;
                    border-bottom: 1px solid rgba(226,232,240,0.5);
                }}
                .tab-button {{
                    flex: 1;
                    padding: 16px 20px;
                    background: transparent;
                    border: none;
                    cursor: pointer;
                    font-weight: 500;
                    transition: all 0.3s ease;
                    border-bottom: 3px solid transparent;
                    font-size: 0.95em;
                    color: #4a5568;
                    font-family: inherit;
                    position: relative;
                }}
                .tab-button:hover {{
                    background: rgba(255,255,255,0.6);
                    color: #2d3748;
                }}
                .tab-button.active {{
                    background: rgba(255,255,255,0.9);
                    color: #007bff;
                    border-bottom: 3px solid #007bff;
                    font-weight: 600;
                }}
                .tab-content {{ display: none; padding: 24px; }}
                .tab-content.active {{ display: block; }}

                /* 榜单样式 */
                .leaderboard {{ background: transparent; }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    font-size: 0.95em;
                    background: white;
                    border-radius: 8px;
                    overflow: hidden;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                }}
                th, td {{
                    padding: 12px 16px;
                    text-align: left;
                    border-bottom: 1px solid rgba(226,232,240,0.5);
                }}
                th {{
                    background: linear-gradient(135deg, #f7fafc, #edf2f7);
                    font-weight: 600;
                    color: #4a5568;
                    font-size: 0.9em;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }}
                tr:hover {{ background: rgba(59,130,246,0.05); }}
                .buy {{ color: #38a169; font-weight: 600; }}
                .sell {{ color: #e53e3e; font-weight: 600; }}
                .rank {{
                    font-weight: 700;
                    color: #2d3748;
                    background: linear-gradient(45deg, #667eea, #764ba2);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    background-clip: text;
                }}
                .score {{
                    font-family: 'JetBrains Mono', 'Fira Code', 'Monaco', monospace;
                    font-weight: 600;
                    color: #2d3748;
                }}
                .no-data {{
                    text-align: center;
                    color: #718096;
                    font-style: italic;
                    padding: 60px 20px;
                    font-size: 1.1em;
                }}
                .timestamp {{
                    font-size: 0.9em;
                    color: #718096;
                    text-align: center;
                    margin-top: 30px;
                    font-weight: 500;
                }}
                .timeframe-badge {{
                    background: linear-gradient(45deg, #667eea, #764ba2);
                    color: white;
                    padding: 4px 10px;
                    border-radius: 12px;
                    font-size: 0.8em;
                    margin-left: 8px;
                    font-weight: 500;
                    box-shadow: 0 2px 4px rgba(102,126,234,0.3);
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🚀 TET多时间框架信号榜单 📊</h1>

                <div class="control-panel">
                    <span class="status-indicator status-active" id="statusIndicator"></span>
                    <span id="statusText">自动刷新: 激活</span>
                    <span class="countdown" id="countdown">下次刷新: {refresh}秒</span>

                    <label for="refreshInterval">刷新间隔:</label>
                    <select id="refreshInterval" onchange="updateRefreshInterval()">
                        <option value="5" {'selected' if refresh == 5 else ''}>5秒</option>
                        <option value="10" {'selected' if refresh == 10 else ''}>10秒</option>
                        <option value="15" {'selected' if refresh == 15 else ''}>15秒</option>
                        <option value="30" {'selected' if refresh == 30 else ''}>30秒</option>
                        <option value="60" {'selected' if refresh == 60 else ''}>60秒</option>
                        <option value="120" {'selected' if refresh == 120 else ''}>2分钟</option>
                        <option value="300" {'selected' if refresh == 300 else ''}>5分钟</option>
                    </select>

                    <button id="pauseBtn" onclick="toggleRefresh()" class="refresh-btn">⏸️ 暂停</button>
                    <button onclick="location.reload()" class="refresh-btn">🔄 立即刷新</button>
                </div>
        """

        # 生成三个独立的信号类型区域
        if not available_timeframes:
            html_content += """
                <div class="no-data">
                    <h2>📭 暂无数据</h2>
                    <p>没有检测到任何时间框架的榜单数据。请确保监控服务正在运行。</p>
                </div>
            """
        else:
            # 时间框架显示名称映射
            timeframe_display_map = {
                "15m": "15分钟",
                "30m": "30分钟",
                "1h": "1小时",
                "2h": "2小时",
                "4h": "4小时",
                "1d": "日线"
            }

            # 1. 买入信号区域
            html_content += """
                <div class="signal-section">
                    <h2 class="signal-section-title buy">📈 买入信号榜单</h2>
                    <div class="tab-navigation">
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_display = timeframe_display_map.get(timeframe, timeframe.upper())
                html_content += f"""
                        <button class="tab-button" onclick="switchSignalTab('buy', '{timeframe}')">
                            ⏰ {timeframe_display}<span class="timeframe-badge">{timeframe}</span>
                        </button>
                """

            html_content += """
                    </div>
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_data = all_timeframe_data.get(timeframe, {})
                buy_data = timeframe_data.get("buy", [])

                html_content += f"""
                    <div class="tab-content" id="buy-tab-{timeframe}">
                        <div class="leaderboard">
                """

                if buy_data:
                    html_content += """
                            <table>
                                <thead>
                                    <tr>
                                        <th>排名</th>
                                        <th>交易对</th>
                                        <th>信号强度</th>
                                        <th>信号类型</th>
                                        <th>置信度</th>
                                        <th>价格</th>
                                        <th>说明</th>
                                    </tr>
                                </thead>
                                <tbody>
                    """
                    for item in buy_data[:20]:
                        html_content += f"""
                                    <tr>
                                        <td class="rank">#{item['rank']}</td>
                                        <td><strong>{item['symbol']}</strong></td>
                                        <td class="score">{item['score']:.3f}</td>
                                        <td class="buy">{item['signal_type']}</td>
                                        <td>{item['confidence']:.1f}%</td>
                                        <td>${item['price']:.6f}</td>
                                        <td>{item.get('explanation', '')[:30]}{'...' if len(item.get('explanation', '')) > 30 else ''}</td>
                                    </tr>
                        """
                    html_content += """
                                </tbody>
                            </table>
                    """
                else:
                    html_content += f'<div class="no-data">暂无 {timeframe} 时间框架的买入信号</div>'

                html_content += """
                        </div>
                    </div>
                """

            html_content += """
                </div>
            """

            # 2. 卖出信号区域
            html_content += """
                <div class="signal-section">
                    <h2 class="signal-section-title sell">📉 卖出信号榜单</h2>
                    <div class="tab-navigation">
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_display = timeframe_display_map.get(timeframe, timeframe.upper())
                html_content += f"""
                        <button class="tab-button" onclick="switchSignalTab('sell', '{timeframe}')">
                            ⏰ {timeframe_display}<span class="timeframe-badge">{timeframe}</span>
                        </button>
                """

            html_content += """
                    </div>
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_data = all_timeframe_data.get(timeframe, {})
                sell_data = timeframe_data.get("sell", [])

                html_content += f"""
                    <div class="tab-content" id="sell-tab-{timeframe}">
                        <div class="leaderboard">
                """

                if sell_data:
                    html_content += """
                            <table>
                                <thead>
                                    <tr>
                                        <th>排名</th>
                                        <th>交易对</th>
                                        <th>信号强度</th>
                                        <th>信号类型</th>
                                        <th>置信度</th>
                                        <th>价格</th>
                                        <th>说明</th>
                                    </tr>
                                </thead>
                                <tbody>
                    """
                    for item in sell_data[:20]:
                        html_content += f"""
                                    <tr>
                                        <td class="rank">#{item['rank']}</td>
                                        <td><strong>{item['symbol']}</strong></td>
                                        <td class="score">{item['score']:.3f}</td>
                                        <td class="sell">{item['signal_type']}</td>
                                        <td>{item['confidence']:.1f}%</td>
                                        <td>${item['price']:.6f}</td>
                                        <td>{item.get('explanation', '')[:30]}{'...' if len(item.get('explanation', '')) > 30 else ''}</td>
                                    </tr>
                        """
                    html_content += """
                                </tbody>
                            </table>
                    """
                else:
                    html_content += f'<div class="no-data">暂无 {timeframe} 时间框架的卖出信号</div>'

                html_content += """
                        </div>
                    </div>
                """

            html_content += """
                </div>
            """

            # 3. 全部信号区域
            html_content += """
                <div class="signal-section">
                    <h2 class="signal-section-title all">📊 全部信号榜单</h2>
                    <div class="tab-navigation">
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_display = timeframe_display_map.get(timeframe, timeframe.upper())
                html_content += f"""
                        <button class="tab-button" onclick="switchSignalTab('all', '{timeframe}')">
                            ⏰ {timeframe_display}<span class="timeframe-badge">{timeframe}</span>
                        </button>
                """

            html_content += """
                    </div>
            """

            for i, timeframe in enumerate(available_timeframes):
                timeframe_data = all_timeframe_data.get(timeframe, {})
                all_data = timeframe_data.get("all", [])

                html_content += f"""
                    <div class="tab-content" id="all-tab-{timeframe}">
                        <div class="leaderboard">
                """

                if all_data:
                    html_content += """
                            <table>
                                <thead>
                                    <tr>
                                        <th>排名</th>
                                        <th>交易对</th>
                                        <th>信号强度</th>
                                        <th>信号类型</th>
                                        <th>置信度</th>
                                        <th>价格</th>
                                        <th>说明</th>
                                    </tr>
                                </thead>
                                <tbody>
                    """
                    for item in all_data[:25]:
                        signal_class = "buy" if "BUY" in item['signal_type'] else "sell" if "SELL" in item['signal_type'] else ""
                        html_content += f"""
                                    <tr>
                                        <td class="rank">#{item['rank']}</td>
                                        <td><strong>{item['symbol']}</strong></td>
                                        <td class="score">{item['score']:.3f}</td>
                                        <td class="{signal_class}">{item['signal_type']}</td>
                                        <td>{item['confidence']:.1f}%</td>
                                        <td>${item['price']:.6f}</td>
                                        <td>{item.get('explanation', '')[:30]}{'...' if len(item.get('explanation', '')) > 30 else ''}</td>
                                    </tr>
                        """
                    html_content += """
                                </tbody>
                            </table>
                    """
                else:
                    html_content += f'<div class="no-data">暂无 {timeframe} 时间框架的信号数据</div>'

                html_content += """
                        </div>
                    </div>
                """

            html_content += """
                </div>
            """

        # 页面底部控制区域
        html_content += f"""
                <div style="text-align: center;">
                    <button class="refresh-btn" onclick="location.reload()">🔄 刷新数据</button>
                    <button class="clear-btn" onclick="clearLeaderboards()">🗑️ 清除榜单</button>
                </div>

                <div class="timestamp">
                    📅 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} |
                    📊 监控时间框架: {', '.join(available_timeframes) if available_timeframes else '无'}
                </div>
            </div>

            <script>
                let refreshInterval = {refresh};
                let countdownTimer;
                let autoRefreshTimer;
                let isPaused = false;
                let countdownSeconds = refreshInterval;

                // 信号类型TAB切换功能
                function switchSignalTab(signalType, targetTimeframe) {{
                    // 隐藏该信号类型的所有TAB内容
                    const signalTabContents = document.querySelectorAll(`[id^="${{signalType}}-tab-"]`);
                    signalTabContents.forEach(content => {{
                        content.classList.remove('active');
                    }});

                    // 移除该信号类型的所有TAB按钮的激活状态
                    const signalTabButtons = document.querySelectorAll(`button[onclick*="switchSignalTab('${{signalType}}'"]`);
                    signalTabButtons.forEach(button => {{
                        button.classList.remove('active');
                    }});

                    // 显示目标TAB内容
                    const targetContent = document.getElementById(`${{signalType}}-tab-${{targetTimeframe}}`);
                    if (targetContent) {{
                        targetContent.classList.add('active');
                    }}

                    // 激活对应的TAB按钮
                    const targetButton = document.querySelector(`button[onclick="switchSignalTab('${{signalType}}', '${{targetTimeframe}}')"]`);
                    if (targetButton) {{
                        targetButton.classList.add('active');
                    }}

                    // 保存当前激活的TAB到localStorage
                    localStorage.setItem(`active${{signalType.charAt(0).toUpperCase() + signalType.slice(1)}}Timeframe`, targetTimeframe);
                }}

                // 页面加载时恢复上次选择的TAB
                function initializeTabs() {{
                    const signalTypes = ['buy', 'sell', 'all'];
                    const availableTimeframes = [{', '.join([f"'{tf}'" for tf in available_timeframes])}];

                    signalTypes.forEach(signalType => {{
                        // 尝试恢复保存的TAB选择
                        const storageKey = `active${{signalType.charAt(0).toUpperCase() + signalType.slice(1)}}Timeframe`;
                        const savedTimeframe = localStorage.getItem(storageKey);

                        let targetTimeframe = null;

                        // 检查保存的时间框架是否仍然可用
                        if (savedTimeframe && availableTimeframes.includes(savedTimeframe)) {{
                            targetTimeframe = savedTimeframe;
                        }} else {{
                            // 如果没有保存的TAB或TAB不存在，使用第一个可用的时间框架
                            targetTimeframe = availableTimeframes[0];
                        }}

                        if (targetTimeframe) {{
                            switchSignalTab(signalType, targetTimeframe);
                        }}
                    }});
                }}

                // 清除榜单功能
                async function clearLeaderboards() {{
                    if (confirm('确定要清除所有榜单数据吗？')) {{
                        try {{
                            const response = await fetch('/leaderboard/clear', {{ method: 'DELETE' }});
                            const result = await response.json();
                            if (result.success) {{
                                alert('榜单已清除成功！');
                                location.reload();
                            }} else {{
                                alert('清除失败: ' + result.message);
                            }}
                        }} catch (error) {{
                            alert('清除失败: ' + error.message);
                        }}
                    }}
                }}

                // 更新刷新间隔
                function updateRefreshInterval() {{
                    const newInterval = document.getElementById('refreshInterval').value;
                    const url = new URL(window.location);
                    url.searchParams.set('refresh', newInterval);
                    window.location.href = url.toString();
                }}

                // 切换自动刷新状态
                function toggleRefresh() {{
                    isPaused = !isPaused;
                    const pauseBtn = document.getElementById('pauseBtn');
                    const statusIndicator = document.getElementById('statusIndicator');
                    const statusText = document.getElementById('statusText');

                    if (isPaused) {{
                        pauseBtn.innerHTML = '▶️ 恢复';
                        statusIndicator.className = 'status-indicator status-paused';
                        statusText.textContent = '自动刷新: 已暂停';
                        clearInterval(countdownTimer);
                        clearTimeout(autoRefreshTimer);
                    }} else {{
                        pauseBtn.innerHTML = '⏸️ 暂停';
                        statusIndicator.className = 'status-indicator status-active';
                        statusText.textContent = '自动刷新: 激活';
                        countdownSeconds = refreshInterval;
                        startCountdown();
                    }}
                }}

                // 开始倒计时
                function startCountdown() {{
                    if (isPaused) return;

                    countdownTimer = setInterval(() => {{
                        countdownSeconds--;
                        document.getElementById('countdown').textContent = `下次刷新: ${{countdownSeconds}}秒`;

                        if (countdownSeconds <= 0) {{
                            clearInterval(countdownTimer);
                            if (!isPaused) {{
                                location.reload();
                            }}
                        }}
                    }}, 1000);
                }}

                // 页面加载时开始倒计时并初始化TAB
                window.onload = function() {{
                    initializeTabs();
                    startCountdown();
                }};

                // 页面可见性变化时处理
                document.addEventListener('visibilitychange', function() {{
                    if (document.hidden) {{
                        // 页面隐藏时暂停倒计时
                        clearInterval(countdownTimer);
                    }} else {{
                        // 页面重新显示时恢复倒计时
                        if (!isPaused) {{
                            countdownSeconds = refreshInterval;
                            startCountdown();
                        }}
                    }}
                }});
            </script>
        </body>
        </html>
        """

        return html_content

    except Exception as e:
        logger.error(f"生成HTML页面失败: {e}")
        return f"<html><body><h1>错误</h1><p>{str(e)}</p></body></html>"

# 健康检查端点
@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        # 测试Redis连接
        await redis_client.ping()
        return {
            "status": "healthy",
            "redis": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(status_code=503, detail=f"服务不可用: {str(e)}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='TET信号榜单API服务')
    parser.add_argument('--host', default='0.0.0.0', help='监听地址')
    parser.add_argument('--port', type=int, default=8080, help='监听端口')
    parser.add_argument('--reload', action='store_true', help='开启热重载')

    args = parser.parse_args()

    logger.info(f"启动TET信号榜单API服务...")
    logger.info(f"监听地址: http://{args.host}:{args.port}")
    logger.info(f"API文档: http://{args.host}:{args.port}/docs")
    logger.info(f"榜单页面: http://{args.host}:{args.port}/leaderboard/html")

    uvicorn.run(
        "leaderboard_api:app",
        host=args.host,
        port=args.port,
        reload=args.reload
    )