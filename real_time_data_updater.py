"""
Real-time Data Updater for TET Framework  
实时数据更新服务 - 高频增量更新Redis缓存，90秒间隔保障数据实时性
"""

import asyncio
import json
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys
import os
import time
from asyncio import Semaphore

# 添加src路径以导入现有模块
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor

try:
    from aiolimiter import AsyncLimiter
except ImportError:
    class AsyncLimiter:
        def __init__(self, rate, interval):
            self.interval = interval / rate
            self.last_call = 0
        
        async def __aenter__(self):
            now = time.time()
            elapsed = now - self.last_call
            if elapsed < self.interval:
                await asyncio.sleep(self.interval - elapsed)
            self.last_call = time.time()
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RealTimeDataUpdater:
    """实时数据更新服务 - 90秒高频更新，增量拉取，并发优化"""
    
    def __init__(self):
        self.data_processor = CryptoDataProcessor()
        self.update_interval = 90  # 90秒更新间隔 - 平衡实时性和API限制
        self.max_data_age = 180  # 数据最大延迟3分钟
        self.concurrent_requests = 5  # 并发请求数控制
        self.api_requests_per_second = 8  # API速率限制
        self.incremental_candles = 3  # 增量更新K线数量
        self.is_running = False
        
        # API速率限制器
        self.rate_limiter = AsyncLimiter(self.api_requests_per_second, 1)
        # 并发控制信号量
        self.semaphore = Semaphore(self.concurrent_requests)
        
        # 从配置文件导入交易对列表
        try:
            from config import DEFAULT_SYMBOLS
            self.symbols = DEFAULT_SYMBOLS
            logger.info(f"已从配置文件加载 {len(self.symbols)} 个交易对")
        except ImportError:
            # 如果导入失败，使用默认列表
            self.symbols = [
                "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT",
                "SOL/USDT", "DOGE/USDT", "DOT/USDT", "UNI/USDT", "LINK/USDT",
                "AVAX/USDT", "MEME/USDT", "PUMP/USDT", "PEOPLE/USDT", "BOME/USDT",
                "ARB/USDT", "MATIC/USDT", "FTM/USDT", "SAND/USDT", "AXS/USDT",
                "NEAR/USDT", "ALGO/USDT", "XLM/USDT", "LIT/USDT", "MKR/USDT"
            ]
            logger.warning("配置文件导入失败，使用默认交易对列表")
        
        # K线数据配置
        self.timeframe = '15m'  # 15分钟K线
        self.data_days = 30     # 保持30天数据
        
        # 错峰更新配置（在symbols初始化后设置）
        self._setup_batch_config()
        
    def _setup_batch_config(self):
        """设置批次配置"""
        self.batch1_symbols = self.symbols[::2]  # 偶数索引币种
        self.batch2_symbols = self.symbols[1::2]  # 奇数索引币种
        self.batch_offset = 45  # 批次间隔45秒
        
    async def __aenter__(self):
        await self.data_processor.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.data_processor.cleanup()
    
    def _get_redis_key(self, symbol: str) -> str:
        """获取Redis键名"""
        return f"tet:kline:{symbol.replace('/', '_')}"
    
    def _get_timestamp_key(self, symbol: str) -> str:
        """获取时间戳键名"""
        return f"tet:timestamp:{symbol.replace('/', '_')}"
        
    def _get_system_status_key(self) -> str:
        """获取系统状态键名"""
        return "tet:system:status"
    
    async def validate_data_integrity(self, symbol: str) -> bool:
        """
        验证Redis中数据的完整性
        返回True表示数据完整，False表示需要重新拉取
        """
        try:
            redis_key = self._get_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)
            
            if not cached_data:
                logger.info(f"{symbol}: 无缓存数据，需要拉取")
                return False
            
            data_info = json.loads(cached_data)
            
            # 检查1: 数据时间戳是否过期（超过3分钟）
            last_update = datetime.fromisoformat(data_info['last_update'])
            age_seconds = (datetime.now() - last_update).total_seconds()
            if age_seconds > self.max_data_age:
                logger.info(f"{symbol}: 数据过期({age_seconds:.0f}秒)，需要更新")
                return False
            
            # 检查2: 数据范围是否足够（需要30天）
            data_start = datetime.fromisoformat(data_info['data_start'])
            data_end = datetime.fromisoformat(data_info['data_end'])
            if (data_end - data_start).days < 25:  # 允许一定容差
                logger.info(f"{symbol}: 数据范围不足，需要补充")
                return False
            
            # 检查3: 数据是否过于陈旧（超过最大延迟）
            data_age_seconds = (datetime.now() - data_end).total_seconds()
            if data_age_seconds > self.max_data_age:
                logger.info(f"{symbol}: 数据过于陈旧({data_age_seconds:.0f}秒)，需要更新")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"{symbol}: 数据完整性检查失败: {e}")
            return False
    
    async def fetch_and_store_data(self, symbol: str, force_full: bool = False) -> bool:
        """使用速率限制和增量更新优化的数据获取"""

        try:
            if not force_full:
                # 尝试增量更新
                if await self.validate_data_integrity(symbol):
                    # 数据完整，尝试增量更新最新几根K线
                    latest_data = await self.data_processor.fetch_ohlcv_data(
                        symbol, self.timeframe, limit=self.incremental_candles
                    )
                    
                    if not latest_data.empty:
                        await self._update_cached_data(symbol, latest_data)
                        logger.info(f"{symbol}: 增量更新完成")
                        return True
            
            # 拉取完整30天数据
            logger.info(f"{symbol}: 开始拉取完整数据...")
            historical_data = await self.data_processor.fetch_historical_data(
                symbol, days=self.data_days, timeframe=self.timeframe
            )
            
            if historical_data.empty:
                logger.error(f"{symbol}: 未获取到数据")
                return False
            
            # 存储到Redis
            await self._store_full_data(symbol, historical_data)
            logger.info(f"{symbol}: 完整数据更新完成，共{len(historical_data)}条记录")
            return True
            
        except Exception as e:
            logger.error(f"{symbol}: 数据拉取失败: {e}")
            return False
    
    async def _store_full_data(self, symbol: str, df: pd.DataFrame):
        """存储完整数据到Redis并更新系统状态"""
        """存储完整数据到Redis"""
        redis_key = self._get_redis_key(symbol)
        
        now = datetime.now()
        data_end_time = df.index[-1] if not df.empty else now
        if hasattr(data_end_time, 'to_pydatetime'):
            data_end_time = data_end_time.to_pydatetime()
        data_age_seconds = (now - data_end_time).total_seconds() if isinstance(data_end_time, datetime) else 0
        
        # 构建存储数据
        data_info = {
            "ohlcv_data": df.to_json(orient='index', date_format='iso'),
            "last_candle_time": data_end_time.isoformat() if isinstance(data_end_time, datetime) else df.index[-1].isoformat(),
            "last_update": now.isoformat(),
            "data_start": df.index[0].isoformat(),
            "data_end": df.index[-1].isoformat(),
            "data_completeness": min(len(df) / (30 * 24 * 4), 1.0),  # 30天 * 24小时 * 4个15分钟
            "candle_count": len(df),
            "timeframe": self.timeframe,
            "data_age_seconds": data_age_seconds
        }
        
        # 存储到Redis（24小时过期）
        await self.data_processor.redis_client.setex(
            redis_key, 86400, json.dumps(data_info)
        )
        
        # 更新时间戳
        timestamp_key = self._get_timestamp_key(symbol)
        await self.data_processor.redis_client.setex(
            timestamp_key, 7200, now.isoformat()  # 2小时过期
        )
    
    async def _update_cached_data(self, symbol: str, new_data: pd.DataFrame):
        """增量更新缓存数据"""
        redis_key = self._get_redis_key(symbol)
        
        try:
            # 获取现有数据
            cached_data = await self.data_processor.redis_client.get(redis_key)
            if not cached_data:
                # 如果没有缓存，直接存储新数据
                await self._store_full_data(symbol, new_data)
                return
            
            data_info = json.loads(cached_data)
            existing_df = pd.read_json(data_info['ohlcv_data'], orient='index')
            existing_df.index = pd.to_datetime(existing_df.index)
            
            # 合并数据（去重）
            combined_df = pd.concat([existing_df, new_data]).drop_duplicates()
            combined_df.sort_index(inplace=True)
            
            # 保持30天数据量
            cutoff_date = datetime.now() - timedelta(days=self.data_days)
            combined_df = combined_df[combined_df.index >= cutoff_date]
            
            # 更新存储
            await self._store_full_data(symbol, combined_df)
            
        except Exception as e:
            logger.error(f"{symbol}: 增量更新失败，执行完整更新: {e}")
            await self.fetch_and_store_data(symbol, force_full=True)
    
    async def update_all_symbols_concurrent(self):
        """并发更新所有符号的数据"""
        start_time = time.time()
        logger.info(f"开始并发更新{len(self.symbols)}个交易对的数据...")
        
        # 创建并发任务
        tasks = []
        for symbol in self.symbols:
            task = self.rate_limited_update(symbol)
            tasks.append(task)
        
        # 等待所有任务完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 统计结果
        success_count = sum(1 for result in results if result is True)
        failed_count = len(results) - success_count
        elapsed_time = time.time() - start_time
        
        logger.info(f"并发数据更新完成: {success_count}/{len(self.symbols)} 成功, "
                   f"{failed_count} 失败, 耗时 {elapsed_time:.1f}秒")
        
        # 更新系统状态
        await self._update_system_status({
            "last_full_scan": datetime.now().isoformat(),
            "active_symbols": len(self.symbols),
            "successful_updates": success_count,
            "failed_updates": failed_count,
            "update_duration_seconds": elapsed_time,
            "data_freshness_avg": await self._calculate_avg_freshness()
        })
        
        return success_count, failed_count
    
    async def rate_limited_update(self, symbol: str) -> bool:
        """使用速率限制和信号量控制的更新"""
        async with self.semaphore:
            try:
                return await self.fetch_and_store_data(symbol)
            except Exception as e:
                logger.error(f"{symbol}: 更新失败: {e}")
                return False
    
    async def update_all_symbols(self):
        """兼容性方法 - 调用并发更新"""
        return await self.update_all_symbols_concurrent()
        
    async def _update_system_status(self, status_info: Dict):
        """更新系统状态到Redis"""
        try:
            status_key = self._get_system_status_key()
            await self.data_processor.redis_client.setex(
                status_key, 7200, json.dumps(status_info)  # 2小时过期
            )
        except Exception as e:
            logger.error(f"更新系统状态失败: {e}")
    
    async def _calculate_avg_freshness(self) -> float:
        """计算平均数据新鲜度"""
        try:
            now = datetime.now()
            total_age = 0
            valid_count = 0
            
            for symbol in self.symbols:
                timestamp_key = self._get_timestamp_key(symbol)
                timestamp_data = await self.data_processor.redis_client.get(timestamp_key)
                
                if timestamp_data:
                    try:
                        timestamp_str = timestamp_data.decode('utf-8') if isinstance(timestamp_data, bytes) else timestamp_data
                        last_update = datetime.fromisoformat(timestamp_str)
                        age_seconds = (now - last_update).total_seconds()
                        total_age += age_seconds
                        valid_count += 1
                    except Exception:
                        pass
            
            return total_age / valid_count if valid_count > 0 else self.max_data_age
        except Exception as e:
            logger.error(f"计算数据新鲜度失败: {e}")
            return self.max_data_age
    
    async def check_stale_data(self) -> List[str]:
        """检查并返回过期数据的符号列表"""
        stale_symbols = []
        now = datetime.now()
        
        for symbol in self.symbols:
            timestamp_key = self._get_timestamp_key(symbol)
            timestamp_data = await self.data_processor.redis_client.get(timestamp_key)
            
            if not timestamp_data:
                stale_symbols.append(symbol)
            else:
                try:
                    timestamp_str = timestamp_data.decode('utf-8') if isinstance(timestamp_data, bytes) else timestamp_data
                    last_update = datetime.fromisoformat(timestamp_str)
                    if (now - last_update).total_seconds() > self.max_data_age:
                        stale_symbols.append(symbol)
                except Exception:
                    stale_symbols.append(symbol)
        
        return stale_symbols
        
    async def urgent_update(self, symbols: List[str]):
        """紧急更新指定符号的数据"""
        if not symbols:
            return
            
        logger.info(f"紧急更新过期数据: {symbols}")
        tasks = [self.rate_limited_update(symbol) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = sum(1 for result in results if result is True)
        logger.info(f"紧急更新完成: {success_count}/{len(symbols)} 成功")
    
    async def run_continuous(self):
        """持续运行实时数据更新服务 - 90秒高频更新"""
        self.is_running = True
        logger.info(f"实时数据更新服务启动")
        logger.info(f"更新间隔: {self.update_interval}秒")
        logger.info(f"并发请求数: {self.concurrent_requests}")
        logger.info(f"API速率限制: {self.api_requests_per_second}请求/秒")
        logger.info(f"最大数据延迟: {self.max_data_age}秒")
        
        # 首次启动时进行完整更新
        logger.info("执行首次完整数据更新...")
        await self.update_all_symbols_concurrent()
        
        while self.is_running:
            try:
                loop_start = time.time()
                
                # 检查过期数据并优先更新
                stale_symbols = await self.check_stale_data()
                if stale_symbols:
                    await self.urgent_update(stale_symbols)
                
                # 正常更新周期
                if self.is_running:
                    await self.update_all_symbols_concurrent()
                
                # 计算剩余等待时间
                elapsed = time.time() - loop_start
                wait_time = max(0, self.update_interval - elapsed)
                
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    
            except KeyboardInterrupt:
                logger.info("收到停止信号，正在关闭...")
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"更新循环出错: {e}")
                await asyncio.sleep(60)  # 出错后等待1分钟再继续
        
        logger.info("实时数据更新服务已停止")
    
    def stop(self):
        """停止服务"""
        self.is_running = False

async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TET实时数据更新服务')
    parser.add_argument('--interval', type=int, default=90, help='更新间隔（秒）')
    parser.add_argument('--concurrent', type=int, default=5, help='并发请求数')
    parser.add_argument('--max-age', type=int, default=180, help='数据最大延迟（秒）')
    
    args = parser.parse_args()
    
    logger.info("启动TET实时数据更新服务...")
    logger.info(f"配置: 间隔{args.interval}秒, 并发{args.concurrent}, 最大延迟{args.max_age}秒")
    
    async with RealTimeDataUpdater() as updater:
        # 应用命令行参数
        if args.interval != 90:
            updater.update_interval = args.interval
        if args.concurrent != 5:
            updater.concurrent_requests = args.concurrent
            updater.semaphore = Semaphore(args.concurrent)
        if args.max_age != 180:
            updater.max_data_age = args.max_age
            
        try:
            await updater.run_continuous()
        except KeyboardInterrupt:
            logger.info("用户中断，正在优雅关闭...")

if __name__ == "__main__":
    asyncio.run(main())