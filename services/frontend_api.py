"""
TET Framework Frontend API
专门为React前端设计的API接口

基于leaderboard_api.py重构，优化API响应结构和性能
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Union
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, Query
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

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="TET Frontend API",
    description="专为React前端设计的TET框架API",
    version="1.0.0"
)

# 配置CORS - 允许前端域名访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "http://127.0.0.1:3000"],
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

class APIResponse:
    """标准API响应格式"""
    @staticmethod
    def success(data=None, message="操作成功", **kwargs):
        response = {
            "success": True,
            "message": message,
            "timestamp": datetime.now().isoformat(),
        }
        if data is not None:
            response["data"] = data
        response.update(kwargs)
        return response

    @staticmethod
    def error(message="操作失败", code=500, **kwargs):
        response = {
            "success": False,
            "message": message,
            "error_code": code,
            "timestamp": datetime.now().isoformat(),
        }
        response.update(kwargs)
        return response

async def get_leaderboard_data(leaderboard_key: str, limit: int = 50, timeframe: str = "15m") -> List[Dict]:
    """
    从Redis获取榜单数据（优化版）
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

            # 构建响应数据
            item = {
                "rank": i + 1,
                "symbol": symbol_str,
                "score": float(score),
                "signal_type": signal_info.get("signal_type", "UNKNOWN"),
                "confidence": signal_info.get("confidence", 0),
                "price": signal_info.get("price", 0),
                "explanation": signal_info.get("explanation", ""),
                "updated_at": signal_info.get("calculated_at", ""),
                # TET框架核心指标
                "anchored_trend": signal_info.get("anchored_trend", 0),
                "emotion_index": signal_info.get("emotion_index", 0),
                "timing_indicator": signal_info.get("timing_indicator", 0)
            }
            leaderboard.append(item)

        return leaderboard

    except Exception as e:
        logger.error(f"获取榜单数据失败: {e}")
        return []

@app.get("/")
async def root():
    """API根路径"""
    return APIResponse.success({
        "name": "TET Frontend API",
        "version": "1.0.0",
        "description": "专为React前端设计的TET框架API",
        "endpoints": {
            "market_overview": "/api/market-overview",
            "leaderboards": "/api/leaderboard/{buy|sell|all}",
            "volatility": "/api/volatility-ranking",
            "timeframes": "/api/timeframes"
        }
    })

@app.get("/api/timeframes")
async def get_timeframes():
    """获取可用的时间框架列表"""
    try:
        pattern = "tet:leaderboard:*"
        keys = await redis_client.keys(pattern)

        timeframes = set()
        for key in keys:
            key_str = key.decode('utf-8') if isinstance(key, bytes) else key
            parts = key_str.split(':')
            if len(parts) >= 4:
                timeframes.add(parts[2])

        return APIResponse.success(
            data=sorted(list(timeframes)),
            count=len(timeframes)
        )

    except Exception as e:
        logger.error(f"获取时间框架失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/leaderboard/{signal_type}")
async def get_leaderboard(
    signal_type: str,
    timeframe: str = Query("15m", description="时间框架"),
    limit: int = Query(50, ge=1, le=100, description="返回记录数限制")
):
    """
    获取指定类型的信号榜单
    signal_type: buy, sell, all
    """
    try:
        if signal_type not in ["buy", "sell", "all"]:
            raise HTTPException(status_code=400, detail="信号类型必须是 buy, sell 或 all")

        leaderboard_key = f"tet:leaderboard:{timeframe}:{signal_type}"
        leaderboard = await get_leaderboard_data(leaderboard_key, limit, timeframe)

        return APIResponse.success(
            data=leaderboard,
            signal_type=signal_type,
            timeframe=timeframe,
            count=len(leaderboard),
            limit=limit
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取{signal_type}榜单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/volatility-ranking")
async def get_volatility_ranking(
    limit: int = Query(50, ge=1, le=100, description="返回记录数限制")
):
    """获取波动率排行榜"""
    try:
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
                "score": float(score),
                "level": volatility_info.get("volatility_score", {}).get("overall_level", "UNKNOWN"),
                "atr_24h_pct": volatility_info.get("atr_24h_pct", 0),
                "io_24h": volatility_info.get("io_24h", 0),
                "turnover_24h_raw": volatility_info.get("turnover_24h_raw", 0),
                "current_price": volatility_info.get("current_price", 0),
                "timeframe_minutes": volatility_info.get("timeframe_minutes", 0),
                "calculated_at": volatility_info.get("calculated_at", "")
            })

        return APIResponse.success(
            data=volatility_ranking,
            count=len(volatility_ranking),
            limit=limit
        )

    except Exception as e:
        logger.error(f"获取波动率榜单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/market-overview")
async def get_market_overview(
    timeframes: str = Query("15m,1h,4h,1d", description="时间框架列表，逗号分隔")
):
    """获取市场概览数据"""
    try:
        timeframes_list = [tf.strip() for tf in timeframes.split(",") if tf.strip()]

        # 获取市场制度数据
        regime_data = await get_market_regime_data(timeframes_list)

        # 获取情绪统计数据
        emotion_data = await get_emotion_statistics_data(timeframes_list)

        # 构建市场概览响应
        market_overview = await build_market_overview(regime_data, emotion_data, timeframes_list)

        return APIResponse.success(
            data=market_overview,
            timeframes=timeframes_list
        )

    except Exception as e:
        logger.error(f"获取市场概览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def get_market_regime_data(timeframes: List[str]) -> Dict:
    """获取市场制度数据"""
    try:
        regime_data = {
            "timeframes": {},
            "overall": {
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN",
                "avg_emotion_change_rate": 0,
                "avg_filtered_rate": 0
            }
        }

        all_regimes = []
        all_healths = []
        emotion_change_rates = []
        filtered_rates = []

        for timeframe in timeframes:
            regime_key = f"tet:market_regime:{timeframe}:latest"
            regime_raw = await redis_client.get(regime_key)

            timeframe_regime = {
                "dominant_regime": "UNKNOWN",
                "market_health": "UNKNOWN",
                "regime_distribution": {},
                "emotion_change_rate": 0,
                "filtered_rate": 0,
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
                        "data_available": True
                    })

                    all_regimes.append(timeframe_regime["dominant_regime"])
                    all_healths.append(timeframe_regime["market_health"])
                    emotion_change_rates.append(timeframe_regime["emotion_change_rate"])
                    filtered_rates.append(timeframe_regime["filtered_rate"])

                except json.JSONDecodeError:
                    pass

            regime_data["timeframes"][timeframe] = timeframe_regime

        # 计算整体指标
        if emotion_change_rates:
            regime_data["overall"]["avg_emotion_change_rate"] = sum(emotion_change_rates) / len(emotion_change_rates)
        if filtered_rates:
            regime_data["overall"]["avg_filtered_rate"] = sum(filtered_rates) / len(filtered_rates)

        # 确定整体主导制度
        valid_regimes = [r for r in all_regimes if r != "UNKNOWN"]
        if valid_regimes:
            regime_data["overall"]["dominant_regime"] = max(set(valid_regimes), key=valid_regimes.count)

        # 确定整体市场健康度
        health_priority = {"STRESSED": 4, "HEALTHY_BEAR": 3, "HEALTHY_BULL": 2, "NEUTRAL": 1, "UNKNOWN": 0}
        valid_healths = [h for h in all_healths if h != "UNKNOWN"]
        if valid_healths:
            regime_data["overall"]["market_health"] = max(valid_healths, key=lambda x: health_priority.get(x, 0))

        return regime_data

    except Exception as e:
        logger.error(f"获取市场制度数据失败: {e}")
        return {"timeframes": {}, "overall": {}}

async def get_emotion_statistics_data(timeframes: List[str]) -> Dict:
    """获取情绪统计数据"""
    try:
        emotion_data = {
            "timeframes": {},
            "overall": {
                "sentiment_bias": "NEUTRAL",
                "volatility_level": "UNKNOWN",
                "avg_mean_emotion": 0,
                "avg_std_emotion": 0
            }
        }

        all_means = []
        all_stds = []
        all_volatilities = []
        all_sentiments = []

        for timeframe in timeframes:
            emotion_key = f"tet:emotion_stats:{timeframe}"
            emotion_raw = await redis_client.get(emotion_key)

            timeframe_emotion = {
                "sentiment_bias": "NEUTRAL",
                "volatility_level": "UNKNOWN",
                "mean_emotion": 0,
                "std_emotion": 0,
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
                        "data_available": True
                    })

                    all_means.append(timeframe_emotion["mean_emotion"])
                    all_stds.append(timeframe_emotion["std_emotion"])
                    all_volatilities.append(timeframe_emotion["volatility_level"])
                    all_sentiments.append(timeframe_emotion["sentiment_bias"])

                except json.JSONDecodeError:
                    pass

            emotion_data["timeframes"][timeframe] = timeframe_emotion

        # 计算整体指标
        if all_means:
            emotion_data["overall"]["avg_mean_emotion"] = sum(all_means) / len(all_means)
        if all_stds:
            emotion_data["overall"]["avg_std_emotion"] = sum(all_stds) / len(all_stds)

        # 确定整体情绪偏向
        valid_sentiments = [s for s in all_sentiments if s != "NEUTRAL"]
        if valid_sentiments:
            emotion_data["overall"]["sentiment_bias"] = max(set(valid_sentiments), key=valid_sentiments.count)

        # 确定整体波动水平
        volatility_priority = {"HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNKNOWN": 0}
        valid_volatilities = [v for v in all_volatilities if v != "UNKNOWN"]
        if valid_volatilities:
            emotion_data["overall"]["volatility_level"] = max(valid_volatilities, key=lambda x: volatility_priority.get(x, 0))

        return emotion_data

    except Exception as e:
        logger.error(f"获取情绪统计数据失败: {e}")
        return {"timeframes": {}, "overall": {}}

async def build_market_overview(regime_data: Dict, emotion_data: Dict, timeframes: List[str]) -> Dict:
    """构建市场概览数据"""
    try:
        # 获取信号统计
        total_symbols = 0
        all_anchored_trends = []

        timeframes_stats = {}
        for timeframe in timeframes:
            pattern = f"tet:signal:{timeframe}:*"
            signal_keys = await redis_client.keys(pattern)

            buy_signals = sell_signals = neutral_signals = 0
            anchored_trends = []

            for key in signal_keys:
                signal_data = await redis_client.get(key)
                if signal_data:
                    try:
                        signal_info = json.loads(signal_data)
                        anchored_trend = signal_info.get("anchored_trend", 0)
                        signal_type = signal_info.get("signal_type", "NEUTRAL")

                        if anchored_trend is not None:
                            try:
                                trend_val = float(anchored_trend)
                                if not (np.isnan(trend_val) or np.isinf(trend_val)):
                                    anchored_trends.append(trend_val)
                                    all_anchored_trends.append(trend_val)
                            except (ValueError, TypeError):
                                pass

                        if "BUY" in signal_type:
                            buy_signals += 1
                        elif "SELL" in signal_type:
                            sell_signals += 1
                        else:
                            neutral_signals += 1

                    except json.JSONDecodeError:
                        continue

            timeframes_stats[timeframe] = {
                "symbols_count": len(signal_keys),
                "buy_signals": buy_signals,
                "sell_signals": sell_signals,
                "neutral_signals": neutral_signals,
                "avg_anchored_trend": statistics.mean(anchored_trends) if anchored_trends else 0
            }
            total_symbols += len(signal_keys)

        # 计算理论时机指标
        avg_emotion = emotion_data["overall"]["avg_mean_emotion"]
        avg_anchored_trend = statistics.mean(all_anchored_trends) if all_anchored_trends else 0
        theoretical_timing = avg_anchored_trend - avg_emotion

        # 构建最终响应
        market_overview = {
            "summary": {
                "total_symbols": total_symbols,
                "avg_emotion_index": avg_emotion,
                "avg_anchored_trend": avg_anchored_trend,
                "theoretical_timing": theoretical_timing,

                # 市场制度
                "dominant_regime": regime_data["overall"]["dominant_regime"],
                "market_health": regime_data["overall"]["market_health"],
                "emotion_change_rate": regime_data["overall"]["avg_emotion_change_rate"],
                "filtered_rate": regime_data["overall"]["avg_filtered_rate"],

                # 情绪分析
                "sentiment_bias": emotion_data["overall"]["sentiment_bias"],
                "volatility_level": emotion_data["overall"]["volatility_level"],
                "emotion_std": emotion_data["overall"]["avg_std_emotion"],
            },
            "timeframes": {}
        }

        # 整合时间框架数据
        for timeframe in timeframes:
            regime_tf = regime_data["timeframes"].get(timeframe, {})
            emotion_tf = emotion_data["timeframes"].get(timeframe, {})
            stats_tf = timeframes_stats.get(timeframe, {})

            market_overview["timeframes"][timeframe] = {
                **regime_tf,
                **emotion_tf,
                **stats_tf
            }

        return market_overview

    except Exception as e:
        logger.error(f"构建市场概览失败: {e}")
        return {"summary": {}, "timeframes": {}}

@app.delete("/api/leaderboard/clear")
async def clear_leaderboards(
    timeframe: Optional[str] = Query(None, description="时间框架，留空清除所有")
):
    """清除榜单数据"""
    try:
        if timeframe:
            keys = [
                f"tet:leaderboard:{timeframe}:buy",
                f"tet:leaderboard:{timeframe}:sell",
                f"tet:leaderboard:{timeframe}:all"
            ]
        else:
            pattern = "tet:leaderboard:*"
            redis_keys = await redis_client.keys(pattern)
            keys = [key.decode('utf-8') if isinstance(key, bytes) else key for key in redis_keys]

        deleted_count = 0
        for key in keys:
            result = await redis_client.delete(key)
            if result > 0:
                deleted_count += 1

        return APIResponse.success(
            message=f"成功清除 {deleted_count} 个榜单",
            deleted_count=deleted_count,
            timeframe=timeframe or "all"
        )

    except Exception as e:
        logger.error(f"清除榜单失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """健康检查"""
    try:
        await redis_client.ping()
        return APIResponse.success({
            "redis": "connected",
            "status": "healthy"
        })
    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise HTTPException(status_code=503, detail="服务不可用")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='TET Frontend API服务')
    parser.add_argument('--host', default='0.0.0.0', help='监听地址')
    parser.add_argument('--port', type=int, default=8000, help='监听端口')
    parser.add_argument('--reload', action='store_true', help='开启热重载')

    args = parser.parse_args()

    logger.info(f"启动TET Frontend API服务...")
    logger.info(f"监听地址: http://{args.host}:{args.port}")
    logger.info(f"API文档: http://{args.host}:{args.port}/docs")

    uvicorn.run(
        "frontend_api:app",
        host=args.host,
        port=args.port,
        reload=args.reload
    )