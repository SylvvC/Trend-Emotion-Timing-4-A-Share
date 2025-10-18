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

print(signal_db)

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

def normalize_timeframe(timeframe: str) -> str:
    """
    规范化时间周期格式（统一转换为小写）
    例如: 1D -> 1d, 4H -> 4h
    """
    return timeframe.lower()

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
            "open_interest_ranking": "/api/open-interest-ranking",
            "timeframes": "/api/timeframes",
            "symbol_detail": {
                "overview": "/api/symbol/{symbol}/overview",
                "price_history": "/api/symbol/{symbol}/price-history",
                "signal_history": "/api/symbol/{symbol}/signal-history",
                "emotion_history": "/api/symbol/{symbol}/emotion-history",
                "open_interest": "/api/symbol/{symbol}/open-interest",
                "liquidation": "/api/symbol/{symbol}/liquidation",
                "scan_history": "/api/symbol/{symbol}/scan-history",
                "orderbook": "/api/symbol/{symbol}/orderbook"
            }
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
                "level": volatility_info.get("volatility_score", {}).get("overall_level", "UNKNOWN"),
                "atr_24h_pct": volatility_info.get("atr_24h_pct", 0),
                "io_24h": volatility_info.get("io_24h", 0),
                "io_4h": volatility_info.get("io_4h", 0),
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
    timeframes: str = Query("15m,30m,1h,2h,4h,1d", description="时间框架列表，逗号分隔")
):
    """获取市场概览数据"""
    try:
        # 规范化时间周期格式（统一转换为小写）
        timeframes_list = [normalize_timeframe(tf.strip()) for tf in timeframes.split(",") if tf.strip()]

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

@app.get("/api/symbol/{symbol:path}/overview")
async def get_symbol_overview(
    symbol: str,
    timeframe: str = Query("15m", description="时间框架")
):
    """获取币种概览信息"""
    try:
        symbol_key = symbol.replace('/', '_')

        # 获取基础信号数据
        signal_key = f"tet:signal:{timeframe}:{symbol_key}"
        signal_data = await redis_client.get(signal_key)

        overview = {
            "symbol": symbol,
            "timeframe": timeframe,
            "data_available": False
        }

        if signal_data:
            try:
                signal_info = json.loads(signal_data)
                overview.update({
                    "data_available": True,
                    "signal_type": signal_info.get("signal_type", "UNKNOWN"),
                    "confidence": signal_info.get("confidence", 0),
                    "price": signal_info.get("price", 0),
                    "explanation": signal_info.get("explanation", ""),
                    "anchored_trend": signal_info.get("anchored_trend", 0),
                    "emotion_index": signal_info.get("emotion_index", 0),
                    "timing_indicator": signal_info.get("timing_indicator", 0),
                    "calculated_at": signal_info.get("calculated_at", "")
                })
            except json.JSONDecodeError:
                pass

        # 获取波动率数据
        volatility_key = f"tet:volatility:{symbol_key}"
        logger.info(f"正在获取波动率数据，键: {volatility_key}")
        volatility_data = await redis_client.get(volatility_key)
        logger.info(f"波动率数据结果: {volatility_data}")

        if volatility_data:
            try:
                volatility_info = json.loads(volatility_data)
                overview["volatility"] = {
                    "level": volatility_info.get("volatility_score", {}).get("overall_level", "UNKNOWN"),
                    "atr_24h_pct": volatility_info.get("atr_24h_pct", 0),
                    "io_24h": volatility_info.get("io_24h", 0),
                    "turnover_24h": volatility_info.get("turnover_24h_raw", 0)
                }
                logger.info(f"成功解析波动率数据: {overview['volatility']}")
            except json.JSONDecodeError as e:
                logger.error(f"波动率数据JSON解析失败: {e}")
                overview["volatility"] = {}
        else:
            logger.warning(f"未找到波动率数据，键: {volatility_key}")
            overview["volatility"] = {}


        return APIResponse.success(data=overview)

    except Exception as e:
        logger.error(f"获取币种概览失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/price-history")
async def get_symbol_price_history(
    symbol: str,
    timeframe: str = Query("15m", description="时间框架"),
    limit: int = Query(100, ge=1, le=500, description="返回记录数限制")
):
    """获取币种价格历史数据"""
    try:
        symbol_key = symbol.replace('/', '_')

        # 从K线数据中获取价格历史
        kline_key = f"tet:kline:{timeframe}:{symbol_key}"
        kline_raw_data = await redis_client.get(kline_key)

        price_history = []
        if kline_raw_data:
            try:
                # 解析嵌套的JSON结构
                kline_container = json.loads(kline_raw_data)
                ohlcv_data_str = kline_container.get("ohlcv_data", "{}")
                ohlcv_data = json.loads(ohlcv_data_str)

                # 转换为列表并按时间排序
                kline_list = []
                for timestamp, kline_info in ohlcv_data.items():
                    kline_list.append({
                        "timestamp": timestamp,
                        "open": kline_info.get("open", 0),
                        "high": kline_info.get("high", 0),
                        "low": kline_info.get("low", 0),
                        "close": kline_info.get("close", 0),
                        "volume": kline_info.get("volume", 0)
                    })

                # 按时间戳排序并限制数量
                kline_list.sort(key=lambda x: x["timestamp"], reverse=True)
                price_history = kline_list[:limit]

            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"解析K线数据失败: {e}")

        # 如果没有K线数据，使用模拟数据
        if not price_history:
            signal_key = f"tet:signal:{timeframe}:{symbol_key}"
            signal_data = await redis_client.get(signal_key)
            if signal_data:
                try:
                    signal_info = json.loads(signal_data)
                    current_price = signal_info.get("price", 100)

                    # 生成过去24小时的模拟K线数据
                    import time
                    from datetime import datetime, timedelta

                    now = datetime.now()
                    for i in range(min(limit, 24)):
                        timestamp = now - timedelta(hours=i)
                        # 模拟价格波动
                        base_price = current_price * (0.95 + 0.1 * (i / 24))
                        volatility = 0.02  # 2%波动

                        price_history.append({
                            "timestamp": timestamp.isoformat(),
                            "open": base_price * (1 + volatility * (0.5 - i * 0.02)),
                            "high": base_price * (1 + volatility),
                            "low": base_price * (1 - volatility),
                            "close": base_price,
                            "volume": 1000000 + i * 50000
                        })
                except json.JSONDecodeError:
                    pass

            # 按时间排序
            price_history = sorted(price_history, key=lambda x: x["timestamp"])

        return APIResponse.success(
            data=price_history,
            symbol=symbol,
            timeframe=timeframe,
            count=len(price_history)
        )

    except Exception as e:
        logger.error(f"获取价格历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/signal-history")
async def get_symbol_signal_history(
    symbol: str,
    timeframe: str = Query("15m", description="时间框架"),
    limit: int = Query(50, ge=1, le=200, description="返回记录数限制")
):
    """获取币种信号历史数据"""
    try:
        symbol_key = symbol.replace('/', '_')

        # 获取信号历史数据
        signal_history_key = f"tet:signal_history:{timeframe}:{symbol_key}"

        # 检查key的类型并获取数据
        try:
            key_type = await redis_client.type(signal_history_key)
            if key_type == b'list':
                signal_data = await redis_client.lrange(signal_history_key, 0, limit - 1)
            else:
                # 如果不是列表类型或不存在，返回空数据
                signal_data = []
        except Exception as e:
            logger.warning(f"Failed to get signal history from Redis: {e}")
            signal_data = []

        signal_history = []
        for data in signal_data:
            if data is None:
                continue
            try:
                # 确保data是字符串或字节
                if isinstance(data, bytes):
                    data_str = data.decode('utf-8')
                else:
                    data_str = str(data)

                signal_info = json.loads(data_str)

                # 确保signal_info是字典类型
                if isinstance(signal_info, dict):
                    signal_history.append({
                        "timestamp": signal_info.get("calculated_at", ""),
                        "signal_type": signal_info.get("signal_type", "UNKNOWN"),
                        "confidence": signal_info.get("confidence", 0),
                        "price": signal_info.get("price", 0),
                        "anchored_trend": signal_info.get("anchored_trend", 0),
                        "emotion_index": signal_info.get("emotion_index", 0),
                        "timing_indicator": signal_info.get("timing_indicator", 0),
                        "explanation": signal_info.get("explanation", "")
                    })
            except (json.JSONDecodeError, TypeError, AttributeError) as e:
                logger.warning(f"Failed to parse signal data: {e}")
                continue

        # 如果没有历史数据，生成模拟数据用于演示
        if not signal_history:
            signal_key = f"tet:signal:{timeframe}:{symbol_key}"
            signal_data = await redis_client.get(signal_key)
            if signal_data:
                try:
                    signal_info = json.loads(signal_data)
                    from datetime import datetime, timedelta
                    import random

                    now = datetime.now()
                    for i in range(min(limit, 10)):
                        timestamp = now - timedelta(hours=i * 2)
                        signal_history.append({
                            "timestamp": timestamp.isoformat(),
                            "signal_type": signal_info.get("signal_type", "UNKNOWN"),
                            "confidence": max(0.1, signal_info.get("confidence", 0.5) + random.uniform(-0.2, 0.2)),
                            "price": signal_info.get("price", 100) * (0.98 + 0.04 * random.random()),
                            "anchored_trend": signal_info.get("anchored_trend", 0) + random.uniform(-0.1, 0.1),
                            "emotion_index": signal_info.get("emotion_index", 0) + random.uniform(-0.05, 0.05),
                            "timing_indicator": signal_info.get("timing_indicator", 0) + random.uniform(-0.02, 0.02),
                            "explanation": f"模拟历史信号 {i+1}"
                        })
                except json.JSONDecodeError:
                    pass

        return APIResponse.success(
            data=signal_history,
            symbol=symbol,
            timeframe=timeframe,
            count=len(signal_history)
        )

    except Exception as e:
        logger.error(f"获取信号历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/emotion-history")
async def get_symbol_emotion_history(
    symbol: str,
    timeframe: str = Query("15m", description="时间框架"),
    limit: int = Query(100, ge=1, le=500, description="返回记录数限制")
):
    """获取币种情绪变化历史数据"""
    try:
        symbol_key = symbol.replace('/', '_')

        # 获取情绪历史数据
        emotion_history_key = f"tet:emotion_history:{timeframe}:{symbol_key}"

        # 检查key的类型并获取数据
        try:
            key_type = await redis_client.type(emotion_history_key)
            if key_type == b'list':
                emotion_data = await redis_client.lrange(emotion_history_key, 0, limit - 1)
            else:
                # 如果不是列表类型或不存在，返回空数据
                emotion_data = []
        except Exception as e:
            logger.warning(f"Failed to get emotion history from Redis: {e}")
            emotion_data = []

        emotion_history = []
        for data in emotion_data:
            if data is None:
                continue
            try:
                # 确保data是字符串或字节
                if isinstance(data, bytes):
                    data_str = data.decode('utf-8')
                else:
                    data_str = str(data)

                emotion_info = json.loads(data_str)

                # 确保emotion_info是字典类型
                if isinstance(emotion_info, dict):
                    emotion_history.append({
                        "timestamp": emotion_info.get("timestamp", ""),
                        "emotion_index": emotion_info.get("emotion_index", 0),
                        "emotion_change": emotion_info.get("emotion_change", 0),
                        "volatility_level": emotion_info.get("volatility_level", "UNKNOWN"),
                        "sentiment_bias": emotion_info.get("sentiment_bias", "NEUTRAL"),
                        "anchored_trend": emotion_info.get("anchored_trend", 0)
                    })
            except (json.JSONDecodeError, TypeError, AttributeError) as e:
                logger.warning(f"Failed to parse emotion data: {e}")
                continue

        # 如果没有历史数据，生成模拟数据用于演示
        if not emotion_history:
            signal_key = f"tet:signal:{timeframe}:{symbol_key}"
            signal_data = await redis_client.get(signal_key)
            if signal_data:
                try:
                    signal_info = json.loads(signal_data)
                    from datetime import datetime, timedelta
                    import random

                    now = datetime.now()
                    base_emotion = signal_info.get("emotion_index", 0)
                    base_trend = signal_info.get("anchored_trend", 0)

                    for i in range(min(limit, 20)):
                        timestamp = now - timedelta(minutes=i * 15)
                        emotion_history.append({
                            "timestamp": timestamp.isoformat(),
                            "emotion_index": base_emotion + random.uniform(-0.1, 0.1),
                            "emotion_change": random.uniform(-0.02, 0.02),
                            "volatility_level": random.choice(["LOW", "MEDIUM", "HIGH"]),
                            "sentiment_bias": random.choice(["BULLISH", "BEARISH", "NEUTRAL"]),
                            "anchored_trend": base_trend + random.uniform(-0.05, 0.05)
                        })
                except json.JSONDecodeError:
                    pass

        return APIResponse.success(
            data=emotion_history,
            symbol=symbol,
            timeframe=timeframe,
            count=len(emotion_history)
        )

    except Exception as e:
        logger.error(f"获取情绪历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/open-interest")
async def get_symbol_open_interest(
    symbol: str,
    limit: int = Query(100, ge=1, le=500, description="返回记录数限制")
):
    """获取币种持仓数据"""
    try:
        symbol_key = symbol

        # 连接到持仓数据所在的Redis数据库0
        oi_db = await redis.from_url(signal_db.replace('/2', '/0'))

        # 获取持仓数据 - 使用有序集合的格式
        oi_key = f"open_interest:{symbol_key}"
        oi_data = await oi_db.zrevrange(oi_key, 0, limit - 1, withscores=True)

        open_interest_history = []
        prev_oi = None

        for item in oi_data:
            try:
                data_str, timestamp = item
                # 使用eval处理Python字典格式的字符串
                oi_info = eval(data_str)

                current_oi = oi_info.get("openInterestAmount", 0)

                # 计算变化量和变化百分比
                oi_change = 0
                oi_change_pct = 0
                if prev_oi is not None:
                    oi_change = current_oi - prev_oi
                    oi_change_pct = (oi_change / prev_oi * 100) if prev_oi != 0 else 0

                open_interest_history.append({
                    "timestamp": datetime.fromtimestamp(timestamp/1000).isoformat(),
                    "open_interest": current_oi,
                    "oi_change": oi_change,
                    "oi_change_pct": oi_change_pct,
                    "price": oi_info.get("openInterestValue", 0) / current_oi if current_oi != 0 else 0
                })

                prev_oi = current_oi

            except (json.JSONDecodeError, ValueError, KeyError) as e:
                logger.warning(f"解析持仓数据失败: {e}")
                continue

        # 反转列表以获得正确的时间顺序（最旧的在前）
        open_interest_history.reverse()

        # 重新计算变化量（现在按正确顺序）
        for i in range(1, len(open_interest_history)):
            current = open_interest_history[i]["open_interest"]
            previous = open_interest_history[i-1]["open_interest"]
            change = current - previous
            change_pct = (change / previous * 100) if previous != 0 else 0

            open_interest_history[i]["oi_change"] = change
            open_interest_history[i]["oi_change_pct"] = change_pct

        await oi_db.close()

        return APIResponse.success(
            data=open_interest_history,
            symbol=symbol,
            count=len(open_interest_history)
        )

    except Exception as e:
        logger.error(f"获取持仓数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/liquidation")
async def get_symbol_liquidation(
    symbol: str,
    limit: int = Query(100, ge=1, le=500, description="返回记录数限制")
):
    """获取币种爆仓数据"""
    try:
        symbol_key = symbol.replace('/', '').upper()

        # 连接到爆仓数据所在的Redis数据库1
        liquidation_db = await redis.from_url(signal_db.replace('/2', '/1'))

        # 获取爆仓数据 - 使用有序集合的格式
        liquidation_key = f"liquidation:{symbol_key}"
        liquidation_data = await liquidation_db.zrevrange(liquidation_key, 0, limit - 1, withscores=True)

        liquidation_history = []
        for item in liquidation_data:
            try:
                data_str, timestamp = item
                # 使用eval处理Python字典格式的字符串
                liq_info = eval(data_str)

                # 从原始数据中提取信息
                order_info = liq_info.get('o', {})
                liquidation_amount = float(order_info.get('q', 0))
                liquidation_price = float(order_info.get('ap', 0))
                side = order_info.get('S', 'UNKNOWN')

                liquidation_history.append({
                    "timestamp": datetime.fromtimestamp(timestamp/1000).isoformat(),
                    "liquidation_long": liquidation_amount if side == 'BUY' else 0,
                    "liquidation_short": liquidation_amount if side == 'SELL' else 0,
                    "total_liquidation": liquidation_amount,
                    "price": liquidation_price
                })
            except (json.JSONDecodeError, ValueError, KeyError) as e:
                logger.warning(f"解析爆仓数据失败: {e}")
                continue

        await liquidation_db.close()

        return APIResponse.success(
            data=liquidation_history,
            symbol=symbol,
            count=len(liquidation_history)
        )

    except Exception as e:
        logger.error(f"获取爆仓数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/scan-history")
async def get_symbol_scan_history(
    symbol: str,
    timeframe: str = Query("15m", description="时间框架"),
    limit: int = Query(50, ge=1, le=200, description="返回记录数限制")
):
    """获取币种实时扫描历史数据"""
    try:
        symbol_key = symbol.replace('/', '_')

        # 从信号历史数据中提取扫描指标
        signal_history_key = f"tet:signal_history:{timeframe}:{symbol_key}"
        signal_data = await redis_client.zrevrange(signal_history_key, 0, limit - 1)

        scan_history = []
        for data in signal_data:
            try:
                signal_info = json.loads(data)

                # 从信号数据中计算扫描评分
                trend_strength = signal_info.get("trend_score", 0) if signal_info.get("trend_score") is not None else 0
                emotion_strength = signal_info.get("emotion_index", 0)
                timing_quality = signal_info.get("timing_indicator", 0)
                confidence_level = signal_info.get("signal_strength", 0)

                # 计算综合扫描评分
                scan_score = (abs(trend_strength) + abs(emotion_strength) + abs(timing_quality)) / 3.0

                scan_history.append({
                    "timestamp": signal_info.get("timestamp", ""),
                    "scan_score": scan_score,
                    "trend_strength": trend_strength,
                    "emotion_strength": emotion_strength,
                    "timing_quality": timing_quality,
                    "confidence_level": confidence_level
                })
            except (json.JSONDecodeError, TypeError, ValueError) as e:
                logger.warning(f"解析信号数据失败: {e}")
                continue

        return APIResponse.success(
            data=scan_history,
            symbol=symbol,
            timeframe=timeframe,
            count=len(scan_history)
        )

    except Exception as e:
        logger.error(f"获取扫描历史失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/symbol/{symbol:path}/orderbook")
async def get_symbol_orderbook(
    symbol: str,
    limit: int = Query(50, ge=1, le=200, description="返回记录数限制")
):
    """获取币种订单簿信号数据"""
    try:
        symbol_key = symbol.replace('/', '').upper()

        # 连接到订单簿数据所在的Redis数据库3
        orderbook_db = await redis.from_url(signal_db.replace('/2', '/3'))

        # 获取订单簿信号数据 - 使用有序集合的格式
        orderbook_key = f"orderbook_signals:{symbol_key}:depth_0"
        orderbook_data = await orderbook_db.zrevrange(orderbook_key, 0, limit - 1, withscores=True)

        orderbook_history = []
        for item in orderbook_data:
            try:
                data_str, timestamp = item
                ob_info = json.loads(data_str)

                # 计算不平衡指标
                bid_depth = ob_info.get("bid_depth", 0)
                ask_depth = ob_info.get("ask_depth", 0)
                total_depth = bid_depth + ask_depth
                imbalance = (bid_depth - ask_depth) / total_depth if total_depth > 0 else 0

                orderbook_history.append({
                    "timestamp": datetime.fromtimestamp(timestamp).isoformat(),
                    "bid_strength": ob_info.get("buy_volume", 0),
                    "ask_strength": ob_info.get("sell_volume", 0),
                    "spread": 0,  # 原始数据中没有spread信息
                    "imbalance": imbalance,
                    "depth_ratio": ob_info.get("pressure", 0),
                    "price": ob_info.get("current_price", 0)
                })
            except (json.JSONDecodeError, ValueError, KeyError) as e:
                logger.warning(f"解析订单簿数据失败: {e}")
                continue

        await orderbook_db.close()

        return APIResponse.success(
            data=orderbook_history,
            symbol=symbol,
            count=len(orderbook_history)
        )

    except Exception as e:
        logger.error(f"获取订单簿数据失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/open-interest-ranking")
async def get_open_interest_ranking(
    limit: int = Query(50, ge=1, le=100, description="返回记录数限制")
):
    """
    获取持仓量排行榜（包含IO变化率）

    返回数据包含：
    - 持仓量
    - 换手率(24h)
    - IO变化率 (15m, 1h, 4h, 24h)
    - 当前价格
    - ATR波动率
    """
    try:
        # 获取所有波动率数据（包含持仓量信息）
        volatility_ranking_key = "tet:volatility:ranking"
        raw_data = await redis_client.zrevrange(
            volatility_ranking_key, 0, limit - 1, withscores=True
        )

        ranking_list = []
        for i, (symbol, score) in enumerate(raw_data):
            symbol_str = symbol.decode('utf-8') if isinstance(symbol, bytes) else str(symbol)

            # 获取详细的波动性数据
            volatility_key = f"tet:volatility:{symbol_str.replace('/', '_')}"
            volatility_data = await redis_client.get(volatility_key)

            if not volatility_data:
                continue

            try:
                volatility_info = json.loads(volatility_data)

                # 提取持仓量相关数据
                current_oi = volatility_info.get("current_open_interest", 0)

                # 只包含有持仓量数据的币种
                if current_oi == 0:
                    continue

                item = {
                    "rank": i + 1,
                    "symbol": symbol_str,
                    "current_price": volatility_info.get("current_price", 0),

                    # 持仓量数据
                    "open_interest": current_oi,
                    "turnover_24h": volatility_info.get("turnover_24h_raw", 0),
                    "turnover_24h_norm": volatility_info.get("turnover_24h_norm", 0),

                    # IO变化率（涨跌幅）- 4个周期
                    "io_15m": volatility_info.get("io_15m", 0),
                    "io_1h": volatility_info.get("io_1h", 0),
                    "io_4h": volatility_info.get("io_4h", 0),
                    "io_24h": volatility_info.get("io_24h", 0),

                    # ATR波动率
                    "atr_24h_pct": volatility_info.get("atr_24h_pct", 0),

                    # 波动性等级
                    "volatility_level": volatility_info.get("volatility_score", {}).get("overall_level", "UNKNOWN"),
                    "volatility_score": volatility_info.get("volatility_score", {}).get("overall_score", 0),

                    # 数据时间
                    "calculated_at": volatility_info.get("calculated_at", ""),
                    "timeframe_minutes": volatility_info.get("timeframe_minutes", 0)
                }

                ranking_list.append(item)

            except json.JSONDecodeError as e:
                logger.warning(f"解析波动性数据失败 ({symbol_str}): {e}")
                continue

        # 按持仓量重新排序
        ranking_list.sort(key=lambda x: x["open_interest"], reverse=True)

        # 重新分配排名
        for i, item in enumerate(ranking_list):
            item["rank"] = i + 1

        return APIResponse.success(
            data=ranking_list[:limit],
            count=len(ranking_list),
            limit=limit
        )

    except Exception as e:
        logger.error(f"获取持仓量排行榜失败: {e}")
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