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

# Add project root and core to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'core'))

from core.data_processor import CryptoDataProcessor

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
        self.update_interval = 180  # 90秒更新间隔 - 平衡实时性和API限制
        self.max_data_age = 540  # 数据最大延迟3分钟
        self.concurrent_requests = 12  # 增加并发请求数控制
        self.api_requests_per_second = 15  # 进一步提高API速率限制
        self.incremental_candles = 6  # 增量更新K线数量
        self.is_running = False

        # === 自适应参数 ===
        self.adaptive_interval = True   # 启用自适应间隔
        self.base_interval = self.update_interval
        self.error_backoff_multiplier = 1.5  # 错误时增加间隔
        self.success_recovery_rate = 0.9     # 成功时恢复间隔
        
        # === 智能更新策略 ===
        self.market_hours_optimization = True  # 市场时间优化
        self.off_peak_multiplier = 2.0        # 非交易活跃期间隔翻倍

        # === 性能监控参数 ===
        self.performance_threshold = {
            'max_update_time': 30,      # 单次更新最大耗时30秒
            'max_failure_rate': 0.1,   # 最大失败率10%
            'memory_limit_mb': 500      # 内存使用限制500MB
        }
        
        # API速率限制器
        self.rate_limiter = AsyncLimiter(self.api_requests_per_second, 1)
        # 并发控制信号量
        self.semaphore = Semaphore(self.concurrent_requests)
        
        # 从配置文件导入交易对列表
        try:
            from core.config import DEFAULT_SYMBOLS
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
        self.data_days = 30     # 基础数据天数
        
        # 错峰更新配置（在symbols初始化后设置）
        self._setup_batch_config()

    def calculate_optimal_interval(self) -> int:
        """动态计算最优更新间隔"""
        current_hour = datetime.now().hour
        
        # 交易活跃时段（UTC时间）
        peak_hours = [7, 8, 9, 13, 14, 15, 21, 22]  # 对应亚洲、欧洲、美洲开盘
        
        base_interval = self.base_interval
        
        # 非活跃时段延长间隔
        if self.market_hours_optimization and current_hour not in peak_hours:
            base_interval = int(base_interval * self.off_peak_multiplier)
        
        # 根据错误率调整
        if hasattr(self, 'recent_error_rate'):
            if self.recent_error_rate > 0.2:  # 错误率超过20%
                base_interval = int(base_interval * self.error_backoff_multiplier)
            elif self.recent_error_rate < 0.05:  # 错误率低于5%
                base_interval = int(base_interval * self.success_recovery_rate)
        
        return max(base_interval, 60)  # 最小1分钟间隔
    
    async def smart_incremental_update(self, symbol: str) -> bool:
        """智能增量更新策略"""
        try:
            # 检查上次更新时间
            last_update_key = self._get_timestamp_key(symbol)
            last_update_data = await self.get_last_update_time(symbol)
            
            if last_update_data:
                time_since_update = (datetime.now() - last_update_data).total_seconds()
                
                # 根据时间间隔调整获取的K线数量
                if time_since_update > 1800:  # 超过30分钟
                    candles_needed = max(int(time_since_update / 900), 10)  # 至少10根
                else:
                    candles_needed = self.incremental_candles
                
                # 限制最大K线数量避免过度获取
                candles_needed = min(candles_needed, 20)
            else:
                candles_needed = self.incremental_candles
            
            # 获取数据
            latest_data = await processor.fetch_ohlcv_data(
                symbol, self.timeframe, limit=candles_needed
            )
            
            return await self._process_incremental_data(symbol, latest_data)
            
        except Exception as e:
            logger.error(f"{symbol}: 智能增量更新失败: {e}")
            return False

    def calculate_resource_usage(self) -> Dict:
        """计算资源使用情况"""
        symbols_count = len(self.symbols)
        
        # 每小时API调用估算
        calls_per_hour = (3600 / self.update_interval) * symbols_count
        
        # 内存使用估算（每个符号约2MB历史数据）
        estimated_memory_mb = symbols_count * 2
        
        # 网络带宽估算（每次请求约10KB）
        bandwidth_per_hour_mb = (calls_per_hour * 10) / 1024
        
        return {
            'api_calls_per_hour': calls_per_hour,
            'estimated_memory_mb': estimated_memory_mb,
            'bandwidth_per_hour_mb': bandwidth_per_hour_mb,
            'update_interval': self.update_interval,
            'concurrent_requests': self.concurrent_requests
        }

    async def performance_health_check(self) -> Dict:
        """性能健康检查"""
        start_time = time.time()
        
        # 测试单个符号更新耗时
        test_symbol = self.symbols[0] if self.symbols else "BTC/USDT"
        test_success = await self.rate_limited_update(test_symbol)
        
        single_update_time = time.time() - start_time
        
        # 估算全部更新耗时
        estimated_full_scan_time = (single_update_time * len(self.symbols)) / self.concurrent_requests
        
        # 计算建议的最小间隔
        recommended_min_interval = max(estimated_full_scan_time * 2, 120)
        
        health_status = {
            'single_update_time': single_update_time,
            'estimated_full_scan_time': estimated_full_scan_time,
            'current_interval': self.update_interval,
            'recommended_min_interval': recommended_min_interval,
            'interval_adequate': self.update_interval >= recommended_min_interval,
            'test_success': test_success
        }
        
        return health_status
        
    def _setup_batch_config(self):
        """设置批次配置"""
        self.batch1_symbols = self.symbols[::2]  # 偶数索引币种
        self.batch2_symbols = self.symbols[1::2]  # 奇数索引币种
        self.batch_offset = 2  # 批次间隔45秒
        
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass
    
    def _get_redis_key(self, symbol: str, timeframe: str = None) -> str:
        """获取Redis键名，包含时间框架信息"""
        tf = timeframe or self.timeframe
        return f"tet:kline:{tf}:{symbol.replace('/', '_')}"
    
    def _get_timestamp_key(self, symbol: str, timeframe: str = None) -> str:
        """获取时间戳键名，包含时间框架信息"""
        tf = timeframe or self.timeframe
        return f"tet:timestamp:{tf}:{symbol.replace('/', '_')}"
        
    def _get_system_status_key(self) -> str:
        """获取系统状态键名"""
        return "tet:system:status"
    
    async def validate_data_integrity(self, symbol: str, processor) -> bool:
        """
        简化的数据验证 - 使用传入的processor实例
        """
        try:
            redis_key = self._get_redis_key(symbol)
            cached_data = await processor.redis_client.get(redis_key)
            
            if not cached_data:
                return False
            
            data_info = json.loads(cached_data)
            
            # 仅检查数据是否过期（超过3分钟）
            last_update = datetime.fromisoformat(data_info['last_update'])
            age_seconds = (datetime.now() - last_update).total_seconds()
            if age_seconds > self.max_data_age:
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"{symbol}: 数据验证失败: {e}")
            return False
    
    async def fetch_and_store_data(self, symbol: str, force_full: bool = False, max_retries: int = 3) -> bool:
        """使用独立processor实例和强化容错的数据获取"""
        
        for attempt in range(max_retries):
            processor = None
            try:
                processor = CryptoDataProcessor()
                await processor.initialize()
                
                if not force_full:
                    # 尝试增量更新
                    if await self.validate_data_integrity(symbol, processor):
                        # 数据完整，尝试增量更新最新几根K线
                        try:
                            latest_data = await processor.fetch_ohlcv_data(
                                symbol, self.timeframe, limit=self.incremental_candles
                            )
                            
                            if not latest_data.empty:
                                await self._update_cached_data(symbol, latest_data, processor)
                                logger.info(f"{symbol}: 增量更新完成")
                                return True
                        except Exception as inc_error:
                            logger.warning(f"{symbol}: 增量更新失败，尝试完整更新: {inc_error}")
                            # 继续到完整更新
                
                # 拉取完整数据 - 确保至少获取512个数据点
                # 先尝试获取足够数据点，如果失败再降级
                try:
                    logger.info(f"{symbol}: 拉取足够历史数据(至少512个数据点)...")
                    # 请求至少550个数据点以确保有余量
                    historical_data = await processor.fetch_ohlcv_data(
                        symbol, self.timeframe, limit=550
                    )

                    if not historical_data.empty and len(historical_data) >= 512:
                        # 存储到Redis
                        await self._store_full_data(symbol, historical_data, processor)
                        logger.info(f"{symbol}: 完整数据更新完成，共{len(historical_data)}条记录")
                        return True
                    else:
                        logger.warning(f"{symbol}: 获取数据点不足，尝试降级策略")
                except Exception as fetch_error:
                    logger.warning(f"{symbol}: 直接获取数据失败: {fetch_error}")
                
                # 降级模式（30天→15天→7天）
                for days in [30, 15, 7]:
                    try:
                        logger.info(f"{symbol}: 拉取{days}天历史数据...")
                        historical_data = await processor.fetch_historical_data(
                            symbol, days=days, timeframe=self.timeframe
                        )

                        if not historical_data.empty and len(historical_data) >= 512:
                            # 存储到Redis
                            await self._store_full_data(symbol, historical_data, processor)
                            logger.info(f"{symbol}: 完整数据更新完成，共{len(historical_data)}条记录({days}天)")
                            return True
                        elif not historical_data.empty:
                            logger.warning(f"{symbol}: 数据点不足{len(historical_data)}个，继续尝试其他策略")
                    except Exception as fetch_error:
                        logger.warning(f"{symbol}: 拉取{days}天数据失败: {fetch_error}")
                        continue

                # 所有天数都失败
                logger.error(f"{symbol}: 所有数据拉取尝试都失败")
                return False

            except Exception as e:
                logger.warning(f"{symbol}: 第{attempt + 1}次尝试失败: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1 * (attempt + 1))  # 指数退避
                    continue
                else:
                    logger.error(f"{symbol}: {max_retries}次尝试后最终失败: {e}")
                    return False
            finally:
                # 确保清理processor资源
                if processor:
                    try:
                        await processor.cleanup()
                    except Exception as cleanup_error:
                        logger.debug(f"{symbol}: processor清理失败: {cleanup_error}")
        
        return False
    
    async def _store_full_data(self, symbol: str, df: pd.DataFrame, processor):
        """存储完整数据到Redis - 使用pipeline批量操作"""
        redis_key = self._get_redis_key(symbol)
        
        now = datetime.now()
        data_end_time = df.index[-1] if not df.empty else now
        if hasattr(data_end_time, 'to_pydatetime'):
            data_end_time = data_end_time.to_pydatetime()
        data_age_seconds = (now - data_end_time).total_seconds() if isinstance(data_end_time, datetime) else 0
        
        # 确保DataFrame索引唯一，避免orient='index'错误
        if df.index.duplicated().any():
            df = df[~df.index.duplicated(keep='last')]
        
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
        
        # 使用pipeline批量操作
        pipe = processor.redis_client.pipeline()
        
        # 存储数据（24小时过期）
        pipe.setex(redis_key, 86400, json.dumps(data_info))
        
        # 更新时间戳
        timestamp_key = self._get_timestamp_key(symbol)
        pipe.setex(timestamp_key, 7200, now.isoformat())
        
        # 执行批量操作
        await pipe.execute()
    
    async def _update_cached_data(self, symbol: str, new_data: pd.DataFrame, processor):
        """增量更新缓存数据"""
        redis_key = self._get_redis_key(symbol)
        
        try:
            # 获取现有数据
            cached_data = await processor.redis_client.get(redis_key)
            if not cached_data:
                # 如果没有缓存，直接存储新数据
                await self._store_full_data(symbol, new_data, processor)
                return
            
            data_info = json.loads(cached_data)
            from io import StringIO
            existing_df = pd.read_json(StringIO(data_info['ohlcv_data']), orient='index')
            existing_df.index = pd.to_datetime(existing_df.index)
            
            # 合并数据（去重并确保索引唯一）
            combined_df = pd.concat([existing_df, new_data]).drop_duplicates()
            combined_df.sort_index(inplace=True)
            
            # 确保索引唯一
            if combined_df.index.duplicated().any():
                combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
            
            # 保持30天数据量
            cutoff_date = datetime.now() - timedelta(days=self.data_days)
            combined_df = combined_df[combined_df.index >= cutoff_date]
            
            # 更新存储
            await self._store_full_data(symbol, combined_df, processor)
            
        except Exception as e:
            logger.error(f"{symbol}: 增量更新失败，执行完整更新: {e}")
            await self.fetch_and_store_data(symbol, force_full=True)
    
    async def update_all_symbols_concurrent(self):
        """批次并发更新所有符号的数据 - 参考real_time_signals.py的批次策略"""
        start_time = time.time()
        logger.info(f"开始批次并发更新{len(self.symbols)}个交易对的数据...")
        
        # 分批处理，避免同时发送太多请求
        batch_size = 15  # 与signals脚本保持一致
        results = []
        
        for i in range(0, len(self.symbols), batch_size):
            batch_symbols = self.symbols[i:i + batch_size]
            logger.info(f"处理批次 {i//batch_size + 1}: {batch_symbols}")
            
            # 创建当前批次的并发任务
            batch_tasks = []
            for symbol in batch_symbols:
                task = self.rate_limited_update(symbol)
                batch_tasks.append(task)
            
            # 等待当前批次完成
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            results.extend(batch_results)
            
            # 批次之间的延迟 - 适当增加间隔防止请求过密
            if i + batch_size < len(self.symbols):
                await asyncio.sleep(2.0)  # 增加到2秒，更稳定
        
        # 统计结果
        success_count = sum(1 for result in results if result is True)
        failed_count = len(results) - success_count
        elapsed_time = time.time() - start_time
        
        # 详细失败统计
        failed_symbols = []
        for i, result in enumerate(results):
            if result is not True:
                failed_symbols.append(self.symbols[i])
        
        logger.info(f"并发数据更新完成: {success_count}/{len(self.symbols)} 成功, "
                   f"{failed_count} 失败, 耗时 {elapsed_time:.1f}秒")
        
        if failed_symbols:
            logger.warning(f"失败的交易对: {', '.join(failed_symbols[:10])}" + 
                          (f" 等{len(failed_symbols)}个" if len(failed_symbols) > 10 else ""))
        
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
            async with self.rate_limiter:
                try:
                    return await self.fetch_and_store_data(symbol)
                except Exception as e:
                    logger.error(f"{symbol}: 更新失败: {e}")
                    return False
    
    async def update_all_symbols(self):
        """兼容性方法 - 调用并发更新"""
        return await self.update_all_symbols_concurrent()
        
    async def _update_system_status(self, status_info: Dict):
        """更新系统状态到Redis - 使用临时processor"""
        processor = None
        try:
            processor = CryptoDataProcessor()
            await processor.initialize()
            status_key = self._get_system_status_key()
            await processor.redis_client.setex(
                status_key, 7200, json.dumps(status_info)  # 2小时过期
            )
        except Exception as e:
            logger.error(f"更新系统状态失败: {e}")
        finally:
            if processor:
                try:
                    await processor.cleanup()
                except Exception:
                    pass
    
    async def _calculate_avg_freshness(self) -> float:
        """计算平均数据新鲜度 - 使用临时processor"""
        processor = None
        try:
            processor = CryptoDataProcessor()
            await processor.initialize()
            
            now = datetime.now()
            total_age = 0
            valid_count = 0
            
            for symbol in self.symbols:
                timestamp_key = self._get_timestamp_key(symbol)
                timestamp_data = await processor.redis_client.get(timestamp_key)
                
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
        finally:
            if processor:
                try:
                    await processor.cleanup()
                except Exception:
                    pass
    
    async def check_stale_data(self) -> List[str]:
        """检查并返回过期数据的符号列表 - 使用临时processor"""
        processor = None
        try:
            processor = CryptoDataProcessor()
            await processor.initialize()
            
            stale_symbols = []
            now = datetime.now()
            
            for symbol in self.symbols:
                timestamp_key = self._get_timestamp_key(symbol)
                timestamp_data = await processor.redis_client.get(timestamp_key)
                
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
        except Exception as e:
            logger.error(f"检查过期数据失败: {e}")
            return []
        finally:
            if processor:
                try:
                    await processor.cleanup()
                except Exception:
                    pass
        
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
    parser.add_argument('--interval', type=int, default=2, help='更新间隔（秒）')
    parser.add_argument('--concurrent', type=int, default=15, help='并发请求数')
    parser.add_argument('--max-age', type=int, default=180, help='数据最大延迟（秒）')
    parser.add_argument('--timeframe', type=str, default='15m', help='K线时间框架 (15m, 30m, 1h, 2h, 4h, 1d)')
    
    args = parser.parse_args()
    
    logger.info("启动TET实时数据更新服务...")
    logger.info(f"配置: 间隔{args.interval}秒, 并发{args.concurrent}, 最大延迟{args.max_age}秒, 时间框架{args.timeframe}")

    async with RealTimeDataUpdater() as updater:

        # 应用命令行参数
        if args.interval != 180:
            updater.update_interval = args.interval
        if args.concurrent != 12:
            updater.concurrent_requests = args.concurrent
            updater.semaphore = Semaphore(args.concurrent)
        if args.max_age != 540:
            updater.max_data_age = args.max_age
        if args.timeframe != '15m':
            updater.timeframe = args.timeframe

        # 启动前进行健康检查
        health = await updater.performance_health_check()
        resource_usage = updater.calculate_resource_usage()
        
        logger.info("=== 性能分析报告 ===")
        logger.info(f"每小时API调用: {resource_usage['api_calls_per_hour']:.0f}")
        logger.info(f"预估内存使用: {resource_usage['estimated_memory_mb']}MB")
        logger.info(f"预估带宽使用: {resource_usage['bandwidth_per_hour_mb']:.1f}MB/小时")
        logger.info(f"单次更新耗时: {health['single_update_time']:.2f}秒")
        logger.info(f"全扫描预估耗时: {health['estimated_full_scan_time']:.1f}秒")
        logger.info(f"当前间隔: {health['current_interval']}秒")
        logger.info(f"建议最小间隔: {health['recommended_min_interval']:.0f}秒")
        logger.info(f"间隔设置{'充足' if health['interval_adequate'] else '过短'}")
        
        if not health['interval_adequate']:
            logger.warning("建议增加更新间隔以避免性能问题")
        
        # 根据健康检查结果调整参数
        if updater.adaptive_interval:
            optimal_interval = updater.calculate_optimal_interval()
            if optimal_interval != updater.update_interval:
                logger.info(f"自适应调整间隔: {updater.update_interval} -> {optimal_interval}")
                updater.update_interval = optimal_interval
        
        # 运行优化后的服务
        try:
            await updater.run_continuous()
        except KeyboardInterrupt:
            logger.info("用户中断，正在优雅关闭...")        
        

if __name__ == "__main__":
    asyncio.run(main())