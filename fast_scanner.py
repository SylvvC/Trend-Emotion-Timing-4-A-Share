"""
Fast Scanner for TET Framework
快速扫描服务 - 并发从Redis缓存读取数据，高性能信号计算，10-15秒完成扫描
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
from concurrent.futures import ThreadPoolExecutor
from io import StringIO

# 添加src路径以导入现有模块
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from trend_emotion_framework import TrendEmotionTimingFramework

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class FastScanner:
    """快速扫描服务 - 并发优化，批量处理，10-15秒完成所有符号扫描"""
    
    def __init__(self):
        self.data_processor = CryptoDataProcessor()
        self.tet_framework = TrendEmotionTimingFramework()
        self.scan_interval = 60  # 1分钟扫描间隔
        self.is_running = False
        
        # 并发优化参数
        self.batch_size = 10  # 每批处理的符号数
        self.max_concurrent_batches = 5  # 最大并发批次数
        self.semaphore = Semaphore(self.max_concurrent_batches)
        
        # 线程池用于 CPU 密集型计算
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        
        # 缓存预加载控制
        self.preload_cache = {}  # 内存预热缓存
        self.cache_ttl = 300  # 缓存有效时间 5分钟
        
        # 从配置文件导入交易对列表（与数据更新服务保持一致）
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
        
        # 基准符号（用于比率分析）
        self.benchmark_symbol = "BTC/USDT"
        self.benchmark_data_cache = None  # 基准数据缓存
        
    async def __aenter__(self):
        await self.data_processor.initialize()
        await self.tet_framework.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.data_processor.cleanup()
        await self.tet_framework.cleanup()
        if self.thread_pool:
            self.thread_pool.shutdown(wait=True)
    
    def _get_kline_redis_key(self, symbol: str) -> str:
        """获取K线数据Redis键名"""
        return f"tet:kline:{symbol.replace('/', '_')}"
    
    def _get_signal_redis_key(self, symbol: str) -> str:
        """获取信号数据Redis键名"""
        return f"tet:signal:{symbol.replace('/', '_')}"
    
    def _get_signal_type_like_realtime(self, timing_value: float) -> str:
        """
        严格按照real_time_signals.py的信号判断逻辑
        
        Args:
            timing_value: 时机指标值
            
        Returns:
            信号类型字符串
        """
        # 阈值设置（与real_time_signals.py第272-273行一致）
        strong_buy_threshold = 1.0
        strong_sell_threshold = -1.0
        
        # 信号判断逻辑（与real_time_signals.py第355-376行一致）
        if timing_value > strong_buy_threshold:  # timing > 1.0
            if timing_value > 1.5:
                return 'STRONG_BUY'
            else:
                return 'BUY'
        elif timing_value < strong_sell_threshold:  # timing < -1.0
            if timing_value < -1.5:
                return 'STRONG_SELL'
            else:
                return 'SELL'
        else:
            return 'HOLD'
    
    
    async def load_cached_data(self, symbol: str) -> Optional[Dict]:
        """从Redis加载缓存的K线数据"""
        try:
            redis_key = self._get_kline_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)
            
            if not cached_data:
                logger.warning(f"{symbol}: 未找到缓存数据")
                return None
            
            data_info = json.loads(cached_data)
            
            # 检查数据是否过期（超过5分钟） - 更严格的时间要求
            last_update = datetime.fromisoformat(data_info['last_update'])
            if datetime.now() - last_update > timedelta(minutes=5):
                age_minutes = (datetime.now() - last_update).total_seconds() / 60
                logger.warning(f"{symbol}: 缓存数据过期({age_minutes:.1f}分钟)")
                return None
            
            # 检查内存缓存
            cache_key = f"{symbol}_{data_info['last_update']}"
            if cache_key in self.preload_cache:
                cache_data, cache_time = self.preload_cache[cache_key]
                if time.time() - cache_time < self.cache_ttl:
                    return cache_data
            
            # 解析OHLCV数据 - 优化解析性能
            df = pd.read_json(StringIO(data_info['ohlcv_data']), orient='index')
            df.index = pd.to_datetime(df.index)
            df.sort_index(inplace=True)
            
            # 转换为data_processor期望的格式
            processed_data = self.data_processor.process_market_data(df)
            
            # 存入内存缓存
            self.preload_cache[cache_key] = (processed_data, time.time())
            
            return processed_data
            
        except Exception as e:
            logger.error(f"{symbol}: 加载缓存数据失败: {e}")
            return None
    
    async def calculate_signal_for_symbol(self, symbol: str, benchmark_data: Optional[Dict] = None) -> Optional[Dict]:
        """为单个交易对计算信号 - 并发优化，线程池加速"""
        try:
            # 加载缓存数据
            market_data = await self.load_cached_data(symbol)
            if not market_data:
                return None
            
            # 使用线程池运行 CPU 密集型计算
            loop = asyncio.get_event_loop()
            indicators = await loop.run_in_executor(
                self.thread_pool,
                self.tet_framework.calculate_complete_indicators,
                market_data, benchmark_data
            )
            
            if not indicators or len(indicators.get('timing_indicator', [])) == 0:
                logger.warning(f"{symbol}: 指标计算结果为空")
                return None
            
            # 提取最新信号
            latest_signal = self._extract_latest_signal(symbol, indicators, market_data)
            
            return latest_signal
            
        except Exception as e:
            logger.error(f"{symbol}: 信号计算失败: {e}")
            return None
    
    def _extract_latest_signal(self, symbol: str, indicators: Dict, market_data: Dict = None) -> Dict:
        """提取最新的信号信息"""
        try:
            # 获取最新的有效值
            timing_indicator = indicators['timing_indicator']
            anchored_trend = indicators['anchored_trend']
            emotion_index = indicators['emotion_index']
            
            # 找到最新的非NaN值
            latest_idx = -1
            for i in range(len(timing_indicator) - 1, -1, -1):
                if not np.isnan(timing_indicator[i]):
                    latest_idx = i
                    break
            
            if latest_idx == -1:
                raise ValueError("未找到有效的信号数据")
            
            # 构建信号结果
            timing_value = float(timing_indicator[latest_idx])
            anchored_value = float(anchored_trend[latest_idx])
            emotion_value = float(emotion_index[latest_idx])
            
            # 获取最新价格（从market_data中提取）
            latest_price = 0.0
            if market_data and 'close' in market_data:
                close_prices = market_data['close']
                if len(close_prices) > latest_idx:
                    latest_price = float(close_prices[latest_idx])
                elif len(close_prices) > 0:
                    latest_price = float(close_prices[-1])  # 取最后一个价格
            
            # 获取信号解释（严格按照real_time_signals.py的逻辑）
            signal_type = self._get_signal_type_like_realtime(timing_value)
            
            # 分类趋势和情绪
            trend_classification = self.tet_framework._classify_trend(anchored_value)
            emotion_classification = self.tet_framework._classify_emotion(emotion_value)
            
            signal_result = {
                "symbol": symbol,
                "timing_indicator": timing_value,
                "anchored_trend": anchored_value,
                "emotion_index": emotion_value,
                "signal_type": signal_type,
                "signal_strength": abs(timing_value),
                "trend_classification": trend_classification,
                "emotion_classification": emotion_classification,
                "price": latest_price,  # 添加价格信息
                "calculated_at": datetime.now().isoformat(),
                "data_points": len(timing_indicator)
            }
            
            return signal_result
            
        except Exception as e:
            logger.error(f"{symbol}: 提取信号失败: {e}")
            return None
    
    async def store_signal_result(self, symbol: str, signal_data: Dict):
        """存储信号结果到Redis"""
        try:
            redis_key = self._get_signal_redis_key(symbol)
            
            # 存储信号数据（1小时过期）
            await self.data_processor.redis_client.setex(
                redis_key, 3600, json.dumps(signal_data)
            )
            
            # 同时更新信号排行榜（按timing_indicator排序）
            await self._update_signal_leaderboard(symbol, signal_data)
            
        except Exception as e:
            logger.error(f"{symbol}: 存储信号结果失败: {e}")
    
    async def _update_signal_leaderboard(self, symbol: str, signal_data: Dict):
        """更新信号排行榜"""
        try:
            # 买入信号排行榜（timing_indicator > 1.0）
            if signal_data['timing_indicator'] > 1.0:
                await self.data_processor.redis_client.zadd(
                    "tet:leaderboard:buy",
                    {symbol: signal_data['timing_indicator']}
                )
            
            # 卖出信号排行榜（timing_indicator < -1.0）
            if signal_data['timing_indicator'] < -1.0:
                await self.data_processor.redis_client.zadd(
                    "tet:leaderboard:sell",
                    {symbol: abs(signal_data['timing_indicator'])}
                )
            
            # 全部信号列表（按绝对值排序）
            await self.data_processor.redis_client.zadd(
                "tet:leaderboard:all",
                {symbol: abs(signal_data['timing_indicator'])}
            )
            
            # 设置排行榜过期时间（1小时）
            await self.data_processor.redis_client.expire("tet:leaderboard:buy", 3600)
            await self.data_processor.redis_client.expire("tet:leaderboard:sell", 3600)
            await self.data_processor.redis_client.expire("tet:leaderboard:all", 3600)
            
        except Exception as e:
            logger.error(f"更新排行榜失败: {e}")
    
    async def preload_benchmark_data(self):
        """预加载基准数据并缓存"""
        if self.benchmark_symbol in self.symbols:
            self.benchmark_data_cache = await self.load_cached_data(self.benchmark_symbol)
            if self.benchmark_data_cache:
                logger.info(f"基准数据 {self.benchmark_symbol} 预加载成功")
            else:
                logger.warning(f"基准数据 {self.benchmark_symbol} 加载失败")
    
    async def batch_calculate_signals(self, symbol_batch: List[str]) -> List[Optional[Dict]]:
        """批量计算信号 - 并发优化"""
        async with self.semaphore:
            tasks = []
            for symbol in symbol_batch:
                # 为基准符号跳过基准数据
                bench_data = self.benchmark_data_cache if symbol != self.benchmark_symbol else None
                task = self.calculate_signal_for_symbol(symbol, bench_data)
                tasks.append(task)
            
            # 并发计算整个批次
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return results
    
    async def scan_all_symbols(self) -> Dict:
        """扫描所有交易对并计算信号 - 并发批量优化"""
        start_time = time.time()
        logger.info(f"开始并发批量扫描{len(self.symbols)}个交易对...")
        logger.info(f"批次大小: {self.batch_size}, 最大并发批次: {self.max_concurrent_batches}")
        
        # 预加载基准数据
        await self.preload_benchmark_data()
        
        # 将符号分批
        symbol_batches = [
            self.symbols[i:i + self.batch_size] 
            for i in range(0, len(self.symbols), self.batch_size)
        ]
        
        logger.info(f"分为 {len(symbol_batches)} 个批次并发处理")
        
        # 并发处理所有批次
        batch_tasks = [self.batch_calculate_signals(batch) for batch in symbol_batches]
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
        
        # 展开批次结果
        results = []
        for batch_result in batch_results:
            if isinstance(batch_result, Exception):
                logger.error(f"批次处理异常: {batch_result}")
                results.extend([None] * self.batch_size)  # 添加占位符
            else:
                results.extend(batch_result)
        
        # 处理结果
        successful_signals = []
        failed_count = 0
        
        for i, result in enumerate(results):
            symbol = self.symbols[i]
            
            if isinstance(result, Exception):
                logger.error(f"{symbol}: 计算异常: {result}")
                failed_count += 1
            elif result is None:
                failed_count += 1
            else:
                successful_signals.append(result)
                # 存储信号结果
                await self.store_signal_result(symbol, result)
        
        elapsed_time = time.time() - start_time
        
        scan_summary = {
            "scan_time": elapsed_time,
            "total_symbols": len(self.symbols),
            "successful_count": len(successful_signals),
            "failed_count": failed_count,
            "signals": successful_signals,
            "timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"扫描完成: {len(successful_signals)}/{len(self.symbols)} 成功, "
                   f"耗时 {elapsed_time:.1f}秒")
        
        return scan_summary
    
    async def run_continuous(self):
        """持续运行扫描服务"""
        self.is_running = True
        logger.info(f"快速扫描服务启动，扫描间隔: {self.scan_interval}秒")
        
        while self.is_running:
            try:
                scan_result = await self.scan_all_symbols()
                
                # 输出简要统计
                logger.info(f"本次扫描: {scan_result['successful_count']}成功, "
                           f"{scan_result['failed_count']}失败, "
                           f"耗时{scan_result['scan_time']:.1f}秒")
                
                # 等待下次扫描
                if self.is_running:
                    await asyncio.sleep(self.scan_interval)
                    
            except KeyboardInterrupt:
                logger.info("收到停止信号，正在关闭...")
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"扫描循环出错: {e}")
                await asyncio.sleep(30)  # 出错后等待30秒再继续
        
        logger.info("快速扫描服务已停止")
    
    async def run_single_scan(self) -> Dict:
        """执行单次扫描（用于测试和手动触发）"""
        logger.info("执行单次快速扫描...")
        return await self.scan_all_symbols()
    
    def stop(self):
        """停止服务"""
        self.is_running = False

async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TET快速扫描服务')
    parser.add_argument('--once', action='store_true', help='只执行一次扫描后退出')
    parser.add_argument('--interval', type=int, default=60, help='扫描间隔（秒）')
    
    args = parser.parse_args()
    
    logger.info("启动TET快速扫描服务...")
    
    async with FastScanner() as scanner:
        if args.interval != 60:
            scanner.scan_interval = args.interval
            
        try:
            if args.once:
                # 单次扫描模式
                result = await scanner.run_single_scan()
                print(f"\n扫描完成:")
                print(f"成功: {result['successful_count']}/{result['total_symbols']}")
                print(f"耗时: {result['scan_time']:.1f}秒")
            else:
                # 持续扫描模式
                await scanner.run_continuous()
                
        except KeyboardInterrupt:
            logger.info("用户中断，正在优雅关闭...")

if __name__ == "__main__":
    asyncio.run(main())