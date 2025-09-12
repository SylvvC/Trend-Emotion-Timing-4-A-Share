#!/usr/bin/env python3
"""
Historical Data Manager for Signal Backtesting
Handles historical data fetching and Redis caching
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import numpy as np
import redis.asyncio as redis
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from data_processor import CryptoDataProcessor

# 添加父目录到路径以导入config
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from config import signal_db

logger = logging.getLogger(__name__)

class HistoricalDataManager:
    """
    管理历史数据的拉取、缓存和检索
    """
    
    def __init__(self, timeframe: str = '15m'):
        self.timeframe = timeframe
        self.redis_client = None
        self.processor = None
        
    async def initialize(self):
        """初始化连接"""
        self.redis_client = await redis.from_url(signal_db)
        self.processor = CryptoDataProcessor()
        await self.processor.initialize()
        logger.info("Historical data manager initialized")
    
    async def cleanup(self):
        """清理连接"""
        if self.processor:
            await self.processor.cleanup()
        if self.redis_client:
            await self.redis_client.aclose()
    
    def _get_cache_key(self, symbol: str, start_date: str, end_date: str) -> str:
        """生成Redis缓存键"""
        symbol_clean = symbol.replace('/', '_')
        return f"backtest:kline:{symbol_clean}:{self.timeframe}:{start_date}:{end_date}"
    
    async def fetch_historical_data(self, symbol: str, lookback_days: int, 
                                  lookback_offset: int = -1) -> Optional[pd.DataFrame]:
        """
        拉取历史数据
        
        Args:
            symbol: 交易对符号
            lookback_days: 回看天数
            lookback_offset: 回看偏移（-1表示从昨天开始）
        
        Returns:
            历史K线数据DataFrame
        """
        try:
            # 计算时间范围
            if lookback_offset == -1:
                # 从昨天开始回看
                end_date = datetime.now() - timedelta(days=1)
            else:
                # 从指定天数前开始
                end_date = datetime.now() - timedelta(days=abs(lookback_offset))
            
            start_date = end_date - timedelta(days=lookback_days)
            
            start_str = start_date.strftime('%Y-%m-%d')
            end_str = end_date.strftime('%Y-%m-%d')
            
            # 检查Redis缓存
            cache_key = self._get_cache_key(symbol, start_str, end_str)
            cached_data = await self.redis_client.get(cache_key)
            
            if cached_data:
                logger.info(f"Loading {symbol} data from cache ({start_str} to {end_str})")
                cache_data = json.loads(cached_data)
                
                # 重建DataFrame
                df = pd.DataFrame(
                    data=cache_data['data'],
                    columns=cache_data['columns'],
                    index=pd.to_datetime(cache_data['index'])
                )
                return df
            
            # 从交易所拉取数据
            logger.info(f"Fetching {symbol} data from exchange ({start_str} to {end_str})")
            
            # 使用现有的数据处理器拉取数据
            data = await self.processor.fetch_historical_data(
                symbol, lookback_days, self.timeframe
            )
            
            if data.empty:
                logger.warning(f"No data received for {symbol}")
                return None
            
            # 过滤到指定时间范围
            mask = (data.index >= start_date) & (data.index <= end_date)
            filtered_data = data[mask].copy()
            
            if len(filtered_data) < 50:  # 确保有足够的数据点
                logger.warning(f"Insufficient data for {symbol}: {len(filtered_data)} points")
                return None
            
            # 缓存到Redis（24小时过期）
            # 转换DataFrame为可序列化的格式
            cache_data = {
                'data': filtered_data.values.tolist(),  # 数据转为列表
                'columns': filtered_data.columns.tolist(),  # 列名
                'index': filtered_data.index.strftime('%Y-%m-%d %H:%M:%S').tolist()  # 时间索引转为字符串
            }
            
            await self.redis_client.setex(
                cache_key, 
                24 * 3600,  # 24小时过期
                json.dumps(cache_data)
            )
            
            logger.info(f"Cached {symbol} data: {len(filtered_data)} points")
            return filtered_data
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return None
    
    async def fetch_batch_data(self, symbols: List[str], lookback_days: int, 
                             lookback_offset: int = -1, 
                             batch_size: int = 10) -> Dict[str, pd.DataFrame]:
        """
        批量拉取历史数据
        
        Args:
            symbols: 交易对列表
            lookback_days: 回看天数
            lookback_offset: 回看偏移
            batch_size: 批次大小
        
        Returns:
            Dict[symbol, DataFrame]
        """
        results = {}
        
        # 分批处理以避免API限制
        for i in range(0, len(symbols), batch_size):
            batch_symbols = symbols[i:i + batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}: {', '.join(batch_symbols)}")
            
            # 并发处理当前批次
            batch_tasks = [
                self.fetch_historical_data(symbol, lookback_days, lookback_offset)
                for symbol in batch_symbols
            ]
            
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            
            # 处理结果
            for symbol, result in zip(batch_symbols, batch_results):
                if isinstance(result, Exception):
                    logger.error(f"Error processing {symbol}: {result}")
                    results[symbol] = None
                else:
                    results[symbol] = result
            
            # 批次间延迟
            if i + batch_size < len(symbols):
                await asyncio.sleep(1.0)
        
        # 统计结果
        successful = sum(1 for v in results.values() if v is not None)
        logger.info(f"Data fetch completed: {successful}/{len(symbols)} symbols successful")
        
        return results
    
    async def get_data_info(self, symbol: str, data: pd.DataFrame) -> Dict:
        """获取数据基本信息"""
        if data is None or data.empty:
            return None
            
        return {
            'symbol': symbol,
            'start_time': data.index[0],
            'end_time': data.index[-1], 
            'data_points': len(data),
            'timeframe': self.timeframe,
            'price_range': {
                'min': float(data['low'].min()),
                'max': float(data['high'].max()),
                'current': float(data['close'].iloc[-1])
            }
        }
    
    async def validate_data_sufficiency(self, data: pd.DataFrame, 
                                      min_points: int = 100) -> bool:
        """验证数据是否足够进行技术分析"""
        if data is None or data.empty:
            return False
        
        if len(data) < min_points:
            return False
        
        # 检查是否有过多的空值
        null_ratio = data.isnull().sum().sum() / (len(data) * len(data.columns))
        if null_ratio > 0.1:  # 超过10%空值则认为数据质量不佳
            return False
        
        return True
    
    async def clear_cache(self, pattern: str = "backtest:kline:*"):
        """清理缓存数据"""
        keys = await self.redis_client.keys(pattern)
        if keys:
            await self.redis_client.delete(*keys)
            logger.info(f"Cleared {len(keys)} cache entries")
        else:
            logger.info("No cache entries to clear")

async def main():
    """测试历史数据管理器"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 测试符号
    test_symbols = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
    
    manager = HistoricalDataManager('15m')
    await manager.initialize()
    
    try:
        # 批量拉取数据
        results = await manager.fetch_batch_data(
            test_symbols, 
            lookback_days=30, 
            lookback_offset=-1,
            batch_size=5
        )
        
        # 显示结果
        print(f"\n{'='*60}")
        print("历史数据拉取测试结果")
        print(f"{'='*60}")
        
        for symbol, data in results.items():
            info = await manager.get_data_info(symbol, data)
            if info:
                print(f"{symbol:12} | 数据点: {info['data_points']:4} | "
                      f"时间: {info['start_time'].strftime('%m-%d')} 到 "
                      f"{info['end_time'].strftime('%m-%d')} | "
                      f"价格: ${info['price_range']['current']:.2f}")
            else:
                print(f"{symbol:12} | 数据获取失败")
    
    finally:
        await manager.cleanup()

if __name__ == "__main__":
    asyncio.run(main())