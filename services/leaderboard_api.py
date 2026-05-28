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
import statistics
import numpy as np

# Add project root and core to Python path
import sys
import os
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'core'))

try:
    from core.config import signal_db
except ImportError:
    # 如果导入失败，使用默认配置
    signal_db = 'redis://localhost:6379/2'

print(signal_db)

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

async def get_leaderboard_data(leaderboard_key: str, limit: int = 50, timeframe: str = "daily") -> List[Dict]:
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
                "updated_at": signal_info.get("calculated_at", ""),
                # 添加TET框架的核心指标
                "anchored_trend": signal_info.get("anchored_trend", 0),
                "emotion_index": signal_info.get("emotion_index", 0),
                "timing_indicator": signal_info.get("timing_indicator", 0)
            })

        return leaderboard

    except Exception as e:
        logger.error(f"获取榜单数据失败: {e}")
        return []

async def get_volatility_ranking_data(limit: int = 50) -> List[Dict]:
    """
    从Redis获取波动率排行榜数据

    Returns:
        波动率排行榜数据列表
    """
    try:
        # 从volatility_monitor.py的Redis键获取数据
        ranking_key = "tet:volatility:ranking"
        raw_data = await redis_client.zrevrange(
            ranking_key, 0, limit - 1, withscores=True
        )

        volatility_ranking = []
        for i, (symbol, score) in enumerate(raw_data):
            symbol_str = symbol.decode('utf-8') if isinstance(symbol, bytes) else str(symbol)

            # 获取详细的波动性数据
            volatility_key = f"tet:volatility:{symbol_str.replace('/', '_')}"
            volatility_data = await redis_client.get(volatility_key)

            volatility_info = {}
            if volatility_data:
                try:
                    volatility_info = json.loads(volatility_data)
                except json.JSONDecodeError:
                    pass

            volatility_ranking.append({
                "rank": i + 1,
                "symbol": symbol_str,
                "level": volatility_info.get("volatility_score", {}).get("overall_level", "UNKNOWN"),
                "atr_24h_pct": volatility_info.get("atr_24h_pct", 0),
                "io_24h": volatility_info.get("io_24h", 0),
                "io_4h": volatility_info.get("io_4h", 0),
                "turnover_24h_raw": volatility_info.get("turnover_24h_raw", 0),
                "current_price": volatility_info.get("current_price", 0),
                "timeframe_minutes": volatility_info.get("timeframe_minutes", 0),
                "calculated_at": volatility_info.get("calculated_at", "")
            })

        return volatility_ranking

    except Exception as e:
        logger.error(f"获取波动率排行榜数据失败: {e}")
        return []

async def get_market_regime_data(timeframes: List[str] = None) -> Dict:
    """
    从Redis获取市场制度(regime)数据

    Args:
        timeframes: 时间框架列表

    Returns:
        市场制度数据字典
    """
    try:
        if not timeframes:
            timeframes = ["daily", "60", "30", "15"]

        regime_data = {
            "timeframes": {},
            "overall": {
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN",
                "avg_emotion_change_rate": 0,
                "avg_filtered_rate": 0
            },
            "updated_at": datetime.now().isoformat()
        }

        all_regimes = []
        all_healths = []
        emotion_change_rates = []
        filtered_rates = []

        for timeframe in timeframes:
            # 获取该时间框架的最新市场制度数据
            regime_key = f"tet:market_regime:{timeframe}:latest"
            regime_raw = await redis_client.get(regime_key)

            timeframe_regime = {
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN",
                "regime_distribution": {},
                "emotion_change_rate": 0,
                "filtered_rate": 0,
                "total_symbols_scanned": 0,
                "symbols_with_signals": 0,
                "data_available": False
            }

            if regime_raw:
                try:
                    regime_info = json.loads(regime_raw)
                    timeframe_regime.update({
                        "dominant_regime": regime_info.get("dominant_regime", "UNKNOWN"),
                        "market_health": regime_info.get("market_health", "UNKNOWN"),
                        "regime_distribution": regime_info.get("regime_distribution", {}),
                        "emotion_change_rate": regime_info.get("emotion_change_rate", 0),
                        "filtered_rate": regime_info.get("filtered_rate", 0),
                        "total_symbols_scanned": regime_info.get("total_symbols_scanned", 0),
                        "symbols_with_signals": regime_info.get("symbols_with_signals", 0),
                        "data_available": True,
                        "timestamp": regime_info.get("timestamp", "")
                    })

                    # 收集整体统计数据
                    all_regimes.append(timeframe_regime["dominant_regime"])
                    all_healths.append(timeframe_regime["market_health"])
                    emotion_change_rates.append(timeframe_regime["emotion_change_rate"])
                    filtered_rates.append(timeframe_regime["filtered_rate"])

                except json.JSONDecodeError:
                    logger.warning(f"解析{timeframe}市场制度数据失败")

            regime_data["timeframes"][timeframe] = timeframe_regime

        # 计算整体指标
        if emotion_change_rates:
            regime_data["overall"]["avg_emotion_change_rate"] = sum(emotion_change_rates) / len(emotion_change_rates)
        if filtered_rates:
            regime_data["overall"]["avg_filtered_rate"] = sum(filtered_rates) / len(filtered_rates)

        # 确定整体主导制度（最常见的非UNKNOWN制度）
        valid_regimes = [r for r in all_regimes if r != "UNKNOWN"]
        if valid_regimes:
            regime_data["overall"]["dominant_regime"] = max(set(valid_regimes), key=valid_regimes.count)

        # 确定整体市场健康度（优先级：STRESSED > HEALTHY_BEAR > HEALTHY_BULL > NEUTRAL）
        health_priority = {"STRESSED": 4, "HEALTHY_BEAR": 3, "HEALTHY_BULL": 2, "NEUTRAL": 1, "UNKNOWN": 0}
        valid_healths = [h for h in all_healths if h != "UNKNOWN"]
        if valid_healths:
            regime_data["overall"]["market_health"] = max(valid_healths, key=lambda x: health_priority.get(x, 0))

        return regime_data

    except Exception as e:
        logger.error(f"获取市场制度数据失败: {e}")
        return {
            "timeframes": {},
            "overall": {
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN",
                "avg_emotion_change_rate": 0,
                "avg_filtered_rate": 0
            },
            "updated_at": datetime.now().isoformat()
        }

async def get_emotion_statistics_data(timeframes: List[str] = None) -> Dict:
    """
    从Redis获取情绪统计数据

    Args:
        timeframes: 时间框架列表

    Returns:
        情绪统计数据字典
    """
    try:
        if not timeframes:
            timeframes = ["daily", "60", "30", "15"]

        emotion_data = {
            "timeframes": {},
            "overall": {
                "sentiment_bias": "NEUTRAL",
                "volatility_level": "UNKNOWN",
                "avg_mean_emotion": 0,
                "avg_std_emotion": 0,
                "avg_change_rate": 0
            },
            "updated_at": datetime.now().isoformat()
        }

        all_means = []
        all_stds = []
        all_change_rates = []
        all_volatilities = []
        all_sentiments = []

        for timeframe in timeframes:
            # 获取该时间框架的情绪统计数据
            emotion_key = f"tet:emotion_stats:{timeframe}"
            emotion_raw = await redis_client.get(emotion_key)

            timeframe_emotion = {
                "sentiment_bias": "NEUTRAL",
                "volatility_level": "UNKNOWN",
                "mean_emotion": 0,
                "std_emotion": 0,
                "change_rate": 0,
                "positive_count": 0,
                "negative_count": 0,
                "neutral_count": 0,
                "total_symbols": 0,
                "data_available": False
            }

            if emotion_raw:
                try:
                    emotion_info = json.loads(emotion_raw)
                    timeframe_emotion.update({
                        "sentiment_bias": emotion_info.get("sentiment_bias", "NEUTRAL"),
                        "volatility_level": emotion_info.get("volatility_level", "UNKNOWN"),
                        "mean_emotion": emotion_info.get("mean_emotion", 0),
                        "std_emotion": emotion_info.get("std_emotion", 0),
                        "change_rate": emotion_info.get("change_rate", 0),
                        "positive_count": emotion_info.get("positive_count", 0),
                        "negative_count": emotion_info.get("negative_count", 0),
                        "neutral_count": emotion_info.get("neutral_count", 0),
                        "total_symbols": emotion_info.get("total_symbols", 0),
                        "data_available": True,
                        "timestamp": emotion_info.get("timestamp", "")
                    })

                    # 收集整体统计数据
                    all_means.append(timeframe_emotion["mean_emotion"])
                    all_stds.append(timeframe_emotion["std_emotion"])
                    all_change_rates.append(timeframe_emotion["change_rate"])
                    all_volatilities.append(timeframe_emotion["volatility_level"])
                    all_sentiments.append(timeframe_emotion["sentiment_bias"])

                except json.JSONDecodeError:
                    logger.warning(f"解析{timeframe}情绪统计数据失败")

            emotion_data["timeframes"][timeframe] = timeframe_emotion

        # 计算整体指标
        if all_means:
            emotion_data["overall"]["avg_mean_emotion"] = sum(all_means) / len(all_means)
        if all_stds:
            emotion_data["overall"]["avg_std_emotion"] = sum(all_stds) / len(all_stds)
        if all_change_rates:
            emotion_data["overall"]["avg_change_rate"] = sum(all_change_rates) / len(all_change_rates)

        # 确定整体情绪偏向（最常见的非NEUTRAL偏向）
        valid_sentiments = [s for s in all_sentiments if s != "NEUTRAL"]
        if valid_sentiments:
            emotion_data["overall"]["sentiment_bias"] = max(set(valid_sentiments), key=valid_sentiments.count)
        elif all_sentiments:
            emotion_data["overall"]["sentiment_bias"] = "NEUTRAL"

        # 确定整体波动水平（优先级：HIGH > MEDIUM > LOW）
        volatility_priority = {"HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNKNOWN": 0}
        valid_volatilities = [v for v in all_volatilities if v != "UNKNOWN"]
        if valid_volatilities:
            emotion_data["overall"]["volatility_level"] = max(valid_volatilities, key=lambda x: volatility_priority.get(x, 0))

        return emotion_data

    except Exception as e:
        logger.error(f"获取情绪统计数据失败: {e}")
        return {
            "timeframes": {},
            "overall": {
                "sentiment_bias": "NEUTRAL",
                "volatility_level": "UNKNOWN",
                "avg_mean_emotion": 0,
                "avg_std_emotion": 0,
                "avg_change_rate": 0
            },
            "updated_at": datetime.now().isoformat()
        }

async def get_market_overview_data(timeframes: List[str] = None) -> Dict:
    """
    获取市场概览数据（整合市场制度和情绪统计数据）

    Args:
        timeframes: 时间框架列表

    Returns:
        增强的市场概览数据字典
    """
    try:
        if not timeframes:
            timeframes = ["daily", "60", "30", "15"]

        # 获取市场制度数据和情绪统计数据
        regime_data = await get_market_regime_data(timeframes)
        emotion_data = await get_emotion_statistics_data(timeframes)

        # 构建增强的市场概览数据
        market_overview = {
            "timeframes": {},
            "summary": {
                # 基础信息
                "total_symbols": 0,
                "avg_emotion_index": emotion_data["overall"]["avg_mean_emotion"],
                "avg_anchored_trend": 0,

                # 市场制度信息
                "dominant_regime": regime_data["overall"]["dominant_regime"],
                "market_health": regime_data["overall"]["market_health"],
                "emotion_change_rate": regime_data["overall"]["avg_emotion_change_rate"],
                "filtered_rate": regime_data["overall"]["avg_filtered_rate"],

                # 情绪分析
                "sentiment_bias": emotion_data["overall"]["sentiment_bias"],
                "volatility_level": emotion_data["overall"]["volatility_level"],
                "emotion_std": emotion_data["overall"]["avg_std_emotion"],

                # TET分析
                "theoretical_timing": 0,
                "market_sentiment": "NEUTRAL",
                "timing_analysis": ""
            },
            "updated_at": datetime.now().isoformat()
        }

        # 获取信号数据用于计算anchored_trend和信号统计
        total_symbols = 0
        all_anchored_trends = []

        for timeframe in timeframes:
            # 获取该时间框架下的信号数据统计
            pattern = f"tet:signal:{timeframe}:*"
            signal_keys = await redis_client.keys(pattern)

            anchored_trends = []
            buy_signals = 0
            sell_signals = 0
            neutral_signals = 0

            for key in signal_keys:
                signal_data = await redis_client.get(key)
                if signal_data:
                    try:
                        signal_info = json.loads(signal_data)
                        anchored_trend = signal_info.get("anchored_trend", 0)
                        signal_type = signal_info.get("signal_type", "NEUTRAL")

                        # 收集anchored_trend数据
                        if anchored_trend is not None:
                            try:
                                trend_val = float(anchored_trend)
                                if not (np.isnan(trend_val) or np.isinf(trend_val)):
                                    anchored_trends.append(trend_val)
                                    all_anchored_trends.append(trend_val)
                            except (ValueError, TypeError):
                                pass

                        # 统计信号类型
                        if "BUY" in signal_type:
                            buy_signals += 1
                        elif "SELL" in signal_type:
                            sell_signals += 1
                        else:
                            neutral_signals += 1

                    except json.JSONDecodeError:
                        continue

            # 整合时间框架数据
            regime_tf_data = regime_data["timeframes"].get(timeframe, {})
            emotion_tf_data = emotion_data["timeframes"].get(timeframe, {})

            avg_anchored_trend = statistics.mean(anchored_trends) if anchored_trends else 0

            timeframe_data = {
                # 基础统计
                "symbols_count": len(signal_keys),
                "avg_anchored_trend": avg_anchored_trend,
                "avg_emotion_index": emotion_tf_data.get("mean_emotion", 0),
                "buy_signals": buy_signals,
                "sell_signals": sell_signals,
                "neutral_signals": neutral_signals,

                # 市场制度数据
                "dominant_regime": regime_tf_data.get("dominant_regime", "UNKNOWN"),
                "market_health": regime_tf_data.get("market_health", "UNKNOWN"),
                "regime_distribution": regime_tf_data.get("regime_distribution", {}),
                "emotion_change_rate": regime_tf_data.get("emotion_change_rate", 0),
                "filtered_rate": regime_tf_data.get("filtered_rate", 0),
                "total_symbols_scanned": regime_tf_data.get("total_symbols_scanned", 0),

                # 情绪统计数据
                "sentiment_bias": emotion_tf_data.get("sentiment_bias", "NEUTRAL"),
                "volatility_level": emotion_tf_data.get("volatility_level", "UNKNOWN"),
                "emotion_std": emotion_tf_data.get("std_emotion", 0),
                "positive_count": emotion_tf_data.get("positive_count", 0),
                "negative_count": emotion_tf_data.get("negative_count", 0),
                "neutral_count": emotion_tf_data.get("neutral_count", 0),

                # 数据可用性
                "regime_data_available": regime_tf_data.get("data_available", False),
                "emotion_data_available": emotion_tf_data.get("data_available", False)
            }

            market_overview["timeframes"][timeframe] = timeframe_data
            total_symbols += len(signal_keys)

        # 计算整体指标
        market_overview["summary"]["total_symbols"] = total_symbols

        if all_anchored_trends:
            market_overview["summary"]["avg_anchored_trend"] = statistics.mean(all_anchored_trends)

        # 基于TET框架的增强分析
        avg_emotion = market_overview["summary"]["avg_emotion_index"]
        avg_anchored_trend = market_overview["summary"]["avg_anchored_trend"]
        dominant_regime = market_overview["summary"]["dominant_regime"]
        market_health = market_overview["summary"]["market_health"]
        sentiment_bias = market_overview["summary"]["sentiment_bias"]
        volatility_level = market_overview["summary"]["volatility_level"]

        # 计算理论时机指标: Timing = Anchored_Trend - Emotion_Index
        theoretical_timing = avg_anchored_trend - avg_emotion
        market_overview["summary"]["theoretical_timing"] = theoretical_timing

        # 基于市场制度和情绪状态的综合分析
        if market_health == "STRESSED":
            if sentiment_bias == "NEGATIVE" or avg_emotion < -0.3:
                sentiment = "EXTREME_FEAR"
                sentiment_desc = f"市场压力大({dominant_regime})，情绪极度悲观，可能存在超卖机会"
                timing_analysis = f"市场制度显示压力 - 关注反弹信号，情绪恐慌可能提供买入机会"
            else:
                sentiment = "STRESSED_NEUTRAL"
                sentiment_desc = f"市场承压({dominant_regime})，情绪相对稳定，需谨慎观察"
                timing_analysis = f"市场承压但情绪中性 - 观望为主，等待明确方向"
        elif market_health in ["HEALTHY_BULL", "HEALTHY_BEAR"]:
            if market_health == "HEALTHY_BULL":
                if sentiment_bias == "POSITIVE" and avg_emotion > 0.3:
                    sentiment = "STRONG_BULL"
                    sentiment_desc = f"健康多头市场，情绪积极，上升趋势确立"
                    timing_analysis = f"健康牛市({dominant_regime}) - 趋势跟随策略，注意过热风险"
                else:
                    sentiment = "MODERATE_BULL"
                    sentiment_desc = f"健康多头市场，情绪温和，可持续上涨"
                    timing_analysis = f"稳健牛市 - 适合逐步建仓或持有优质标的"
            else:  # HEALTHY_BEAR
                if sentiment_bias == "NEGATIVE" and avg_emotion < -0.3:
                    sentiment = "STRONG_BEAR"
                    sentiment_desc = f"健康空头市场，情绪悲观，下跌趋势明确"
                    timing_analysis = f"健康熊市({dominant_regime}) - 防守为主，关注超跌反弹"
                else:
                    sentiment = "MODERATE_BEAR"
                    sentiment_desc = f"健康空头市场，情绪温和，缓慢下跌"
                    timing_analysis = f"温和熊市 - 谨慎操作，等待底部信号"
        else:  # NEUTRAL or UNKNOWN
            if volatility_level == "HIGH":
                sentiment = "VOLATILE_NEUTRAL"
                sentiment_desc = f"市场中性但波动较大，方向不明"
                timing_analysis = f"高波动震荡市 - 适合短线操作，严格止损"
            else:
                sentiment = "CALM_NEUTRAL"
                sentiment_desc = f"市场平静，趋势不明显"
                timing_analysis = f"平静市场 - 耐心等待，寻找结构性机会"

        # 根据理论时机指标进行微调
        if abs(theoretical_timing) > 1.0:
            if theoretical_timing > 1.0:
                timing_analysis += f" | 时机指标({theoretical_timing:.2f})显示强买入信号"
            else:
                timing_analysis += f" | 时机指标({theoretical_timing:.2f})显示强卖出信号"
        elif abs(theoretical_timing) > 0.5:
            if theoretical_timing > 0.5:
                timing_analysis += f" | 时机指标({theoretical_timing:.2f})偏向买入"
            else:
                timing_analysis += f" | 时机指标({theoretical_timing:.2f})偏向卖出"

        market_overview["summary"]["market_sentiment"] = sentiment
        market_overview["summary"]["sentiment_description"] = sentiment_desc
        market_overview["summary"]["timing_analysis"] = timing_analysis

        # 保持向后兼容性的字段
        market_overview["summary"]["avg_trend_strength"] = abs(avg_anchored_trend)
        market_overview["summary"]["emotion_signal"] = sentiment_bias
        market_overview["summary"]["trend_signal"] = dominant_regime

        return market_overview

    except Exception as e:
        logger.error(f"获取市场概览数据失败: {e}")
        return {
            "timeframes": {},
            "summary": {
                "total_symbols": 0,
                "avg_trend_strength": 0,
                "avg_emotion_index": 0,
                "market_sentiment": "UNKNOWN",
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN"
            },
            "updated_at": datetime.now().isoformat()
        }

@app.get("/")
async def root():
    """根路径 - 返回API信息"""
    return {
        "service": "TET信号榜单API",
        "version": "2.0.0",
        "features": [
            "支持多时间框架 (daily, 60, 30, 15)",
            "按时间框架分类存储信号",
            "支持时间框架过滤查询"
        ],
        "endpoints": {
            "买入榜单": "/leaderboard/buy?timeframe=daily",
            "卖出榜单": "/leaderboard/sell?timeframe=daily",
            "全部榜单": "/leaderboard/all?timeframe=daily",
            "可用时间框架": "/leaderboard/timeframes",
            "榜单统计": "/leaderboard/stats",
            "清除榜单": "/leaderboard/clear?timeframe=daily",
            "波动率榜单": "/leaderboard/volatility",
            "市场概览": "/leaderboard/market-overview",
            "HTML页面": "/leaderboard/html?refresh=30",
            "API文档": "/docs"
        },
        "example_usage": {
            "获取日线买入榜单": "/leaderboard/buy?timeframe=daily&limit=20",
            "获取60分钟全部榜单": "/leaderboard/all?timeframe=60&limit=50",
            "清除30分钟榜单": "/leaderboard/clear?timeframe=30",
            "获取波动率榜单": "/leaderboard/volatility?limit=20",
            "获取市场概览": "/leaderboard/market-overview",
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
    timeframe: str = Query("daily", description="时间框架 (daily, 60, 30, 15)")
):
    """
    获取买入信号榜单

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (daily, 60, 30, 15)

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
    timeframe: str = Query("daily", description="时间框架 (daily, 60, 30, 15)")
):
    """
    获取卖出信号榜单

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (daily, 60, 30, 15)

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
    timeframe: str = Query("daily", description="时间框架 (daily, 60, 30, 15)")
):
    """
    获取全部信号榜单（按信号强度排序）

    Args:
        limit: 返回记录数限制 (1-100)
        timeframe: 时间框架 (daily, 60, 30, 15)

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

@app.get("/leaderboard/volatility")
async def get_volatility_leaderboard(
    limit: int = Query(50, ge=1, le=100, description="返回记录数限制 (1-100)")
):
    """
    获取波动率排行榜

    Args:
        limit: 返回记录数限制 (1-100)

    Returns:
        波动率排行榜
    """
    try:
        volatility_ranking = await get_volatility_ranking_data(limit)

        return {
            "success": True,
            "type": "volatility",
            "count": len(volatility_ranking),
            "limit": limit,
            "data": volatility_ranking,
            "updated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取波动率榜单失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取波动率榜单失败: {str(e)}")

@app.get("/leaderboard/market-overview")
async def get_market_overview(
    timeframes: str = Query("daily,60,30,15", description="时间框架列表，用逗号分隔")
):
    """
    获取市场概览（趋势强度和情绪指数）

    Args:
        timeframes: 时间框架列表，用逗号分隔

    Returns:
        市场概览数据
    """
    try:
        timeframes_list = [tf.strip() for tf in timeframes.split(",") if tf.strip()]
        market_data = await get_market_overview_data(timeframes_list)

        return {
            "success": True,
            "type": "market_overview",
            "timeframes_requested": timeframes_list,
            "data": market_data,
            "updated_at": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取市场概览失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取市场概览失败: {str(e)}")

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
        available_timeframes = sorted(timeframes_response.get("timeframes", ["daily"]))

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

        # 获取波动率排行榜数据
        volatility_data = await get_volatility_ranking_data(20)

        # 获取市场概览数据
        market_overview = await get_market_overview_data(available_timeframes)

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>TET综合分析仪表板 - 自动刷新</title>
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
                .tet-timing {{
                    font-weight: 700;
                    background: linear-gradient(45deg, #f57f17, #ff9800);
                    -webkit-background-clip: text;
                    -webkit-text-fill-color: transparent;
                    background-clip: text;
                }}
                .tet-trend {{
                    color: #1565c0;
                    font-weight: 600;
                }}
                .tet-emotion {{
                    color: #e65100;
                    font-weight: 600;
                }}
                .no-data {{
                    text-align: center;
                    color: #718096;
                    font-style: italic;
                    padding: 60px 20px;
                    font-size: 1.1em;
                }}

                /* Tooltip样式 */
                .explanation-cell {{
                    cursor: help;
                    position: relative;
                    max-width: 200px;
                    overflow: hidden;
                    text-overflow: ellipsis;
                    white-space: nowrap;
                }}
                .explanation-cell:hover {{
                    background: rgba(59,130,246,0.1);
                }}
                .explanation-cell[title]:hover::after {{
                    content: attr(title);
                    position: absolute;
                    bottom: 100%;
                    left: 50%;
                    transform: translateX(-50%);
                    background: rgba(45, 55, 72, 0.95);
                    color: white;
                    padding: 12px 16px;
                    border-radius: 8px;
                    font-size: 0.85em;
                    white-space: normal;
                    word-wrap: break-word;
                    max-width: 300px;
                    z-index: 1000;
                    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
                    border: 1px solid rgba(255,255,255,0.1);
                    line-height: 1.4;
                    pointer-events: none;
                }}
                .explanation-cell[title]:hover::before {{
                    content: '';
                    position: absolute;
                    bottom: 90%;
                    left: 50%;
                    transform: translateX(-50%);
                    width: 0;
                    height: 0;
                    border-left: 6px solid transparent;
                    border-right: 6px solid transparent;
                    border-top: 6px solid rgba(45, 55, 72, 0.95);
                    z-index: 1001;
                    pointer-events: none;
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

                /* 市场制度看板样式 */
                .market-regime-overview {{
                    margin-bottom: 30px;
                }}

                .regime-cards-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
                    gap: 20px;
                    margin-bottom: 25px;
                }}

                /* 制度卡片基础样式 */
                .regime-card, .health-card, .sentiment-card, .timing-card {{
                    background: rgba(255, 255, 255, 0.95);
                    backdrop-filter: blur(10px);
                    border-radius: 16px;
                    padding: 20px;
                    text-align: center;
                    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
                    border: 1px solid rgba(255,255,255,0.2);
                    transition: all 0.3s ease;
                    position: relative;
                    overflow: hidden;
                }}

                .regime-card:hover, .health-card:hover, .sentiment-card:hover, .timing-card:hover {{
                    transform: translateY(-5px);
                    box-shadow: 0 12px 40px rgba(0,0,0,0.15);
                }}

                .regime-icon, .health-icon, .sentiment-icon, .timing-icon {{
                    font-size: 2.5em;
                    margin-bottom: 10px;
                    display: block;
                }}

                .regime-card h3, .health-card h3, .sentiment-card h3, .timing-card h3 {{
                    margin: 0 0 10px 0;
                    font-size: 1em;
                    font-weight: 600;
                    color: #4a5568;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }}

                .regime-value, .health-value, .sentiment-value, .timing-value {{
                    font-size: 1.5em;
                    font-weight: 700;
                    margin: 10px 0;
                    color: #2d3748;
                }}

                .regime-desc, .health-desc, .sentiment-desc, .timing-desc {{
                    font-size: 0.85em;
                    color: #718096;
                    line-height: 1.4;
                }}

                /* 制度卡片特定颜色 */
                .regime-bull {{
                    background: linear-gradient(135deg, rgba(72, 187, 120, 0.1), rgba(56, 161, 105, 0.1));
                    border-left: 5px solid #38a169;
                }}
                .regime-bull .regime-value {{ color: #38a169; }}

                .regime-bear {{
                    background: linear-gradient(135deg, rgba(229, 62, 62, 0.1), rgba(197, 48, 48, 0.1));
                    border-left: 5px solid #e53e3e;
                }}
                .regime-bear .regime-value {{ color: #e53e3e; }}

                .regime-ranging, .regime-sideways {{
                    background: linear-gradient(135deg, rgba(237, 137, 54, 0.1), rgba(221, 107, 32, 0.1));
                    border-left: 5px solid #ed8936;
                }}
                .regime-ranging .regime-value, .regime-sideways .regime-value {{ color: #ed8936; }}

                .regime-unknown {{
                    background: linear-gradient(135deg, rgba(113, 128, 150, 0.1), rgba(74, 85, 104, 0.1));
                    border-left: 5px solid #718096;
                }}
                .regime-unknown .regime-value {{ color: #718096; }}

                /* 健康度卡片特定颜色 */
                .health-healthy-bull {{
                    background: linear-gradient(135deg, rgba(72, 187, 120, 0.15), rgba(56, 161, 105, 0.1));
                    border-left: 5px solid #38a169;
                }}
                .health-healthy-bull .health-value {{ color: #38a169; }}

                .health-healthy-bear {{
                    background: linear-gradient(135deg, rgba(229, 62, 62, 0.15), rgba(197, 48, 48, 0.1));
                    border-left: 5px solid #e53e3e;
                }}
                .health-healthy-bear .health-value {{ color: #e53e3e; }}

                .health-stressed {{
                    background: linear-gradient(135deg, rgba(245, 101, 101, 0.2), rgba(229, 62, 62, 0.15));
                    border-left: 5px solid #f56565;
                    animation: pulse-stress 2s infinite;
                }}
                .health-stressed .health-value {{ color: #c53030; font-weight: 800; }}

                .health-neutral {{
                    background: linear-gradient(135deg, rgba(66, 153, 225, 0.1), rgba(49, 130, 206, 0.1));
                    border-left: 5px solid #4299e1;
                }}
                .health-neutral .health-value {{ color: #3182ce; }}

                .health-unknown {{
                    background: linear-gradient(135deg, rgba(113, 128, 150, 0.1), rgba(74, 85, 104, 0.1));
                    border-left: 5px solid #718096;
                }}
                .health-unknown .health-value {{ color: #718096; }}

                @keyframes pulse-stress {{
                    0%, 100% {{ box-shadow: 0 8px 32px rgba(229, 62, 62, 0.1); }}
                    50% {{ box-shadow: 0 8px 32px rgba(229, 62, 62, 0.3); }}
                }}

                /* 情绪卡片特定颜色 */
                .sentiment-positive {{
                    background: linear-gradient(135deg, rgba(72, 187, 120, 0.1), rgba(56, 161, 105, 0.1));
                    border-left: 5px solid #38a169;
                }}
                .sentiment-positive .sentiment-value {{ color: #38a169; }}

                .sentiment-negative {{
                    background: linear-gradient(135deg, rgba(229, 62, 62, 0.1), rgba(197, 48, 48, 0.1));
                    border-left: 5px solid #e53e3e;
                }}
                .sentiment-negative .sentiment-value {{ color: #e53e3e; }}

                .sentiment-neutral {{
                    background: linear-gradient(135deg, rgba(66, 153, 225, 0.1), rgba(49, 130, 206, 0.1));
                    border-left: 5px solid #4299e1;
                }}
                .sentiment-neutral .sentiment-value {{ color: #3182ce; }}

                /* 时机指标卡片特定颜色 */
                .timing-positive {{
                    background: linear-gradient(135deg, rgba(72, 187, 120, 0.15), rgba(56, 161, 105, 0.1));
                    border-left: 5px solid #38a169;
                }}
                .timing-positive .timing-value {{ color: #38a169; font-weight: 800; }}

                .timing-negative {{
                    background: linear-gradient(135deg, rgba(229, 62, 62, 0.15), rgba(197, 48, 48, 0.1));
                    border-left: 5px solid #e53e3e;
                }}
                .timing-negative .timing-value {{ color: #e53e3e; font-weight: 800; }}

                /* 综合分析区域 */
                .market-analysis {{
                    background: linear-gradient(135deg, rgba(247, 250, 252, 0.9), rgba(237, 242, 247, 0.8));
                    border-radius: 12px;
                    padding: 20px;
                    border: 1px solid rgba(226, 232, 240, 0.5);
                }}

                .analysis-header {{
                    font-size: 1.1em;
                    font-weight: 700;
                    color: #2d3748;
                    margin-bottom: 15px;
                    text-align: center;
                }}

                .analysis-content {{
                    space-y: 10px;
                }}

                .analysis-sentiment, .analysis-timing {{
                    margin: 10px 0;
                    padding: 10px 0;
                    line-height: 1.5;
                    color: #4a5568;
                }}

                .analysis-sentiment {{
                    border-bottom: 1px solid rgba(226, 232, 240, 0.6);
                    padding-bottom: 10px;
                }}

                /* 状态徽章样式 */
                .regime-badge, .health-badge, .sentiment-badge {{
                    padding: 4px 10px;
                    border-radius: 8px;
                    font-size: 0.8em;
                    font-weight: 600;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                    color: white;
                    text-shadow: 0 1px 2px rgba(0,0,0,0.3);
                }}

                /* 制度徽章颜色 */
                .regime-badge.regime-bull {{ background: linear-gradient(45deg, #38a169, #48bb78); }}
                .regime-badge.regime-bear {{ background: linear-gradient(45deg, #e53e3e, #f56565); }}
                .regime-badge.regime-ranging, .regime-badge.regime-sideways {{ background: linear-gradient(45deg, #ed8936, #f6ad55); }}
                .regime-badge.regime-unknown {{ background: linear-gradient(45deg, #718096, #a0aec0); }}

                /* 健康度徽章颜色 */
                .health-badge.health-healthy-bull {{ background: linear-gradient(45deg, #38a169, #48bb78); }}
                .health-badge.health-healthy-bear {{ background: linear-gradient(45deg, #e53e3e, #f56565); }}
                .health-badge.health-stressed {{
                    background: linear-gradient(45deg, #c53030, #e53e3e);
                    animation: pulse-badge 1.5s infinite;
                }}
                .health-badge.health-neutral {{ background: linear-gradient(45deg, #4299e1, #63b3ed); }}
                .health-badge.health-unknown {{ background: linear-gradient(45deg, #718096, #a0aec0); }}

                @keyframes pulse-badge {{
                    0%, 100% {{ transform: scale(1); }}
                    50% {{ transform: scale(1.05); }}
                }}

                /* 情绪徽章颜色 */
                .sentiment-badge.sentiment-positive {{ background: linear-gradient(45deg, #38a169, #48bb78); }}
                .sentiment-badge.sentiment-negative {{ background: linear-gradient(45deg, #e53e3e, #f56565); }}
                .sentiment-badge.sentiment-neutral {{ background: linear-gradient(45deg, #4299e1, #63b3ed); }}

                /* 信号计数样式 */
                .signal-count {{
                    font-family: 'JetBrains Mono', 'Fira Code', 'Monaco', monospace;
                    font-weight: 600;
                }}

                .signal-count .buy {{ color: #38a169; }}
                .signal-count .sell {{ color: #e53e3e; }}
                .signal-count .neutral {{ color: #718096; }}

                /* 数据状态样式 */
                .data-status {{
                    font-weight: 600;
                    font-size: 0.9em;
                }}

                /* 时间框架制度表格样式 */
                .timeframes-regime-table table {{
                    margin-top: 15px;
                }}

                .timeframes-regime-table th {{
                    background: linear-gradient(135deg, #f1f5f9, #e2e8f0);
                    color: #475569;
                }}

                .timeframes-regime-table td {{
                    vertical-align: middle;
                }}

                /* 响应式设计 */
                @media (max-width: 768px) {{
                    .regime-cards-grid {{
                        grid-template-columns: 1fr;
                        gap: 15px;
                    }}

                    .regime-card, .health-card, .sentiment-card, .timing-card {{
                        padding: 15px;
                    }}

                    .regime-icon, .health-icon, .sentiment-icon, .timing-icon {{
                        font-size: 2em;
                    }}

                    .regime-value, .health-value, .sentiment-value, .timing-value {{
                        font-size: 1.3em;
                    }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🚀 TET综合分析仪表板 📊</h1>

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

                <!-- 市场概览区域 -->
                <div class="signal-section">
                    <h2 class="signal-section-title all">🌍 TET市场制度看板</h2>
                    <div style="padding: 24px;">

                        <!-- 市场制度总览卡片 -->
                        <div class="market-regime-overview">
                            <div class="regime-cards-grid">
                                <!-- 主导制度卡片 -->
                                <div class="regime-card regime-{market_overview['summary']['dominant_regime'].lower()}">
                                    <div class="regime-icon">📊</div>
                                    <h3>主导制度</h3>
                                    <div class="regime-value">{market_overview['summary']['dominant_regime']}</div>
                                    <div class="regime-desc">当前市场主导状态</div>
                                </div>

                                <!-- 市场健康度卡片 -->
                                <div class="health-card health-{market_overview['summary']['market_health'].lower().replace('_', '-')}">
                                    <div class="health-icon">❤️</div>
                                    <h3>市场健康度</h3>
                                    <div class="health-value">{market_overview['summary']['market_health']}</div>
                                    <div class="health-desc">整体市场状况</div>
                                </div>

                                <!-- 情绪状态卡片 -->
                                <div class="sentiment-card sentiment-{market_overview['summary']['sentiment_bias'].lower()}">
                                    <div class="sentiment-icon">🎭</div>
                                    <h3>情绪偏向</h3>
                                    <div class="sentiment-value">{market_overview['summary']['sentiment_bias']}</div>
                                    <div class="sentiment-desc">
                                        波动: {market_overview['summary']['volatility_level']} |
                                        变化率: {market_overview['summary']['emotion_change_rate']:.1%}
                                    </div>
                                </div>

                                <!-- 时机指标卡片 -->
                                <div class="timing-card timing-{('positive' if market_overview['summary']['theoretical_timing'] > 0 else 'negative')}">
                                    <div class="timing-icon">⏰</div>
                                    <h3>时机指标</h3>
                                    <div class="timing-value">{market_overview['summary']['theoretical_timing']:.3f}</div>
                                    <div class="timing-desc">
                                        过滤率: {market_overview['summary']['filtered_rate']:.1%} |
                                        监控: {market_overview['summary']['total_symbols']}标的
                                    </div>
                                </div>
                            </div>

                            <!-- 综合分析区域 -->
                            <div class="market-analysis">
                                <div class="analysis-header">🔍 TET综合分析</div>
                                <div class="analysis-content">
                                    <div class="analysis-sentiment">
                                        <strong>{market_overview['summary']['market_sentiment']}</strong>:
                                        {market_overview['summary'].get('sentiment_description', '分析中...')}
                                    </div>
                                    <div class="analysis-timing">
                                        💡 <strong>操作建议</strong>: {market_overview['summary'].get('timing_analysis', '分析中...')}
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- 时间框架制度分布 -->
                        <div class="timeframes-regime-table">
                            <h4 style="margin: 30px 0 15px 0; color: #2d3748; font-size: 1.1em;">⏱️ 多时间框架制度分布</h4>
                            <table>
                                <thead>
                                    <tr>
                                        <th>时间框架</th>
                                        <th>主导制度</th>
                                        <th>健康度</th>
                                        <th>情绪偏向</th>
                                        <th>标的数</th>
                                        <th>信号数</th>
                                        <th>数据状态</th>
                                    </tr>
                                </thead>
                                <tbody>"""

        # 生成时间框架数据行
        timeframe_display_map = {
            "daily": "日线", "60": "60分钟", "30": "30分钟",
            "15": "15分钟", "5": "5分钟", "1": "1分钟"
        }

        for timeframe, data in market_overview['timeframes'].items():
            timeframe_display = timeframe_display_map.get(timeframe, timeframe.upper())

            # 制度状态显示
            regime = data.get('dominant_regime', 'UNKNOWN')
            regime_class = f"regime-{regime.lower()}" if regime != 'UNKNOWN' else "regime-unknown"

            # 健康度状态显示
            health = data.get('market_health', 'UNKNOWN')
            health_class = f"health-{health.lower().replace('_', '-')}" if health != 'UNKNOWN' else "health-unknown"

            # 情绪偏向显示
            sentiment = data.get('sentiment_bias', 'NEUTRAL')
            sentiment_class = f"sentiment-{sentiment.lower()}"

            # 总信号数
            total_signals = data.get('buy_signals', 0) + data.get('sell_signals', 0) + data.get('neutral_signals', 0)

            # 数据可用性
            regime_available = data.get('regime_data_available', False)
            emotion_available = data.get('emotion_data_available', False)
            data_status = "✅ 完整" if (regime_available and emotion_available) else ("⚠️ 部分" if (regime_available or emotion_available) else "❌ 缺失")

            html_content += f"""
                                <tr>
                                    <td><strong>{timeframe_display}</strong></td>
                                    <td><span class="regime-badge {regime_class}">{regime}</span></td>
                                    <td><span class="health-badge {health_class}">{health}</span></td>
                                    <td><span class="sentiment-badge {sentiment_class}">{sentiment}</span></td>
                                    <td>{data.get('symbols_count', 0)}</td>
                                    <td>
                                        <span class="signal-count">
                                            <span class="buy">{data.get('buy_signals', 0)}</span>/
                                            <span class="sell">{data.get('sell_signals', 0)}</span>/
                                            <span class="neutral">{data.get('neutral_signals', 0)}</span>
                                        </span>
                                    </td>
                                    <td><span class="data-status">{data_status}</span></td>
                                </tr>
            """

        html_content += """
                                </tbody>
                            </table>
                        </div>

                    </div>
                </div>

                <!-- 波动率排行榜区域 -->
                <div class="signal-section">
                    <h2 class="signal-section-title all">📈 波动率排行榜（TOP 20）</h2>
                    <div style="padding: 24px;">
        """

        if volatility_data:
            html_content += """
                        <table>
                            <thead>
                                <tr>
                                    <th>排名</th>
                                    <th>交易对</th>
                                    <th>波动等级</th>
                                    <th>ATR 24h%</th>
                                    <th>IO 24h%</th>
                                    <th>IO 4h%</th>
                                    <th>换手率</th>
                                    <th>当前价格</th>
                                </tr>
                            </thead>
                            <tbody>
            """

            for item in volatility_data[:20]:
                turnover_display = f"{item['turnover_24h_raw']:.2f}x" if item['turnover_24h_raw'] > 0 else "N/A"
                level_color = {
                    'EXTREME': 'color: #c62828; font-weight: 700;',
                    'HIGH': 'color: #f57c00; font-weight: 600;',
                    'MEDIUM': 'color: #fbc02d; font-weight: 500;',
                    'LOW': 'color: #388e3c; font-weight: 400;',
                    'MINIMAL': 'color: #757575; font-weight: 300;'
                }.get(item['level'], '')

                html_content += f"""
                                <tr>
                                    <td class="rank">#{item['rank']}</td>
                                    <td><strong>{item['symbol']}</strong></td>
                                    <td style="{level_color}">{item['level']}</td>
                                    <td>{item['atr_24h_pct']:.2f}%</td>
                                    <td>{item['io_24h']:+.2f}%</td>
                                    <td>{item.get('io_4h', 0):+.2f}%</td>
                                    <td>{turnover_display}</td>
                                    <td>${item['current_price']:.6f}</td>
                                </tr>
                """

            html_content += """
                            </tbody>
                        </table>
            """
        else:
            html_content += '<div class="no-data">暂无波动率数据</div>'

        html_content += """
                    </div>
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
                "daily": "日线",
                "60": "60分钟",
                "30": "30分钟",
                "15": "15分钟",
                "5": "5分钟",
                "1": "1分钟"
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
                                        <th>时机指标</th>
                                        <th>锚定趋势</th>
                                        <th>情绪指数</th>
                                        <th>信号类型</th>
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
                                        <td class="score tet-timing">{item.get('timing_indicator', item['score']):.3f}</td>
                                        <td class="score tet-trend">{item.get('anchored_trend', 0):.3f}</td>
                                        <td class="score tet-emotion">{item.get('emotion_index', 0):.3f}</td>
                                        <td class="buy">{item['signal_type']}</td>
                                        <td>${item['price']:.6f}</td>
                                        <td class="explanation-cell" title="{item.get('explanation', '')}">{item.get('explanation', '')[:25]}{'...' if len(item.get('explanation', '')) > 25 else ''}</td>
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
                                        <th>时机指标</th>
                                        <th>锚定趋势</th>
                                        <th>情绪指数</th>
                                        <th>信号类型</th>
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
                                        <td class="score tet-timing">{item.get('timing_indicator', item['score']):.3f}</td>
                                        <td class="score tet-trend">{item.get('anchored_trend', 0):.3f}</td>
                                        <td class="score tet-emotion">{item.get('emotion_index', 0):.3f}</td>
                                        <td class="sell">{item['signal_type']}</td>
                                        <td>${item['price']:.6f}</td>
                                        <td class="explanation-cell" title="{item.get('explanation', '')}">{item.get('explanation', '')[:25]}{'...' if len(item.get('explanation', '')) > 25 else ''}</td>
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
                                        <th>时机指标</th>
                                        <th>锚定趋势</th>
                                        <th>情绪指数</th>
                                        <th>信号类型</th>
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
                                        <td class="score tet-timing">{item.get('timing_indicator', item['score']):.3f}</td>
                                        <td class="score tet-trend">{item.get('anchored_trend', 0):.3f}</td>
                                        <td class="score tet-emotion">{item.get('emotion_index', 0):.3f}</td>
                                        <td class="{signal_class}">{item['signal_type']}</td>
                                        <td>${item['price']:.6f}</td>
                                        <td class="explanation-cell" title="{item.get('explanation', '')}">{item.get('explanation', '')[:25]}{'...' if len(item.get('explanation', '')) > 25 else ''}</td>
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