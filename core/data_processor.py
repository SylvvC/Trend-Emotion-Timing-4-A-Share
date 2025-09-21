"""
Data Processing Module for Trend-Emotion-Timing Framework
Handles cryptocurrency data fetching, processing and storage using existing infrastructure
"""

import asyncio
import aiohttp
import ccxt.async_support as ccxt
import redis.asyncio as redis
import pandas as pd
import numpy as np
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from config import *

logger = logging.getLogger(__name__)

class CryptoDataProcessor:
    """
    Handles cryptocurrency data fetching, processing and caching using Binance API
    """
    
    def __init__(self):
        self.session = None
        self.exchange = None
        self.redis_client = None
        
    async def __aenter__(self):
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()
    
    async def sync_time_with_binance(self):
        """Synchronize local time with Binance server time"""
        try:
            server_time = await self.exchange.fetch_time()
            local_time = self.exchange.milliseconds()
            self.time_difference = server_time - local_time
            logger.info(f"Time difference with Binance: {self.time_difference}ms")
        except Exception as e:
            logger.warning(f"Failed to sync time with Binance: {e}")
            self.time_difference = 0

    async def initialize(self):
        """Initialize aiohttp session, exchange client and Redis connection"""
        # Create aiohttp session
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(
                ssl=False,
                limit=100,
                limit_per_host=30,
                ttl_dns_cache=300,
                use_dns_cache=True,
                keepalive_timeout=30
            ),
            timeout=aiohttp.ClientTimeout(
                total=30,
                connect=10,
                sock_read=20,
                sock_connect=10
            )
        )
        
        # Create exchange client
        self.exchange = ccxt.binance({
            'apiKey': BN_API_KEY,
            'secret': BN_API_SECRET,
            'aiohttp_proxy': HTTP_PROXY,
            'aiohttpClient': self.session,
            'rateLimit': 1200,
            'enableRateLimit': True,
            'options': {
                'defaultType': 'future',
                'adjustForTimeDifference': True,
                'recvWindow': 10000,  # 增加接收窗口到10秒
                'timeDifference': 0   # 初始时间差为0
            },
            'timeout': 30000,
        })
        
        # 同步时间并更新配置
        await self.sync_time_with_binance()
        if hasattr(self, 'time_difference'):
            self.exchange.options['timeDifference'] = self.time_difference
        
        # Connect to Redis
        self.redis_client = await redis.from_url(signal_db)
        
        logger.info("Data processor initialized successfully with time sync")
    
    async def cleanup(self):
        """Clean up connections"""
        cleanup_tasks = []
        
        if self.exchange:
            try:
                cleanup_tasks.append(self.exchange.close())
            except Exception as e:
                logger.warning(f"Error closing exchange: {e}")
        
        if self.session:
            try:
                cleanup_tasks.append(self.session.close())
            except Exception as e:
                logger.warning(f"Error closing session: {e}")
        
        if self.redis_client:
            try:
                cleanup_tasks.append(self.redis_client.close())
            except Exception as e:
                logger.warning(f"Error closing redis client: {e}")
        
        if cleanup_tasks:
            try:
                await asyncio.gather(*cleanup_tasks, return_exceptions=True)
            except Exception as e:
                logger.warning(f"Error during cleanup gather: {e}")
        
        # Set all to None to prevent double cleanup
        self.exchange = None
        self.session = None
        self.redis_client = None
        
        logger.info("Data processor connections closed")
    
    async def fetch_ohlcv_data(self, symbol: str, timeframe: str = '1d', 
                              limit: int = 1000, since: Optional[int] = None) -> pd.DataFrame:
        """
        Fetch OHLCV data for a symbol
        
        Args:
            symbol: Trading symbol (e.g., 'BTC/USDT')
            timeframe: Timeframe ('1d', '4h', '1h', etc.)
            limit: Number of candles to fetch
            since: Timestamp to start from
            
        Returns:
            DataFrame with OHLCV data
        """
        try:
            ohlcv_data = await self.exchange.fetch_ohlcv(
                symbol, timeframe, since, limit
            )
            
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('datetime', inplace=True)
            
            logger.info(f"Fetched {len(df)} candles for {symbol} ({timeframe})")
            return df
            
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return pd.DataFrame()
    
    async def fetch_historical_data(self, symbol: str, days: int = 365, 
                                  timeframe: str = '1d') -> pd.DataFrame:
        """
        Fetch historical data for specified number of days
        
        Args:
            symbol: Trading symbol
            days: Number of days of historical data
            timeframe: Data timeframe
            
        Returns:
            DataFrame with historical OHLCV data
        """
        # Calculate since timestamp
        since = int((datetime.now() - timedelta(days=days)).timestamp() * 1000)
        
        all_data = []
        current_since = since
        
        while True:
            batch_data = await self.fetch_ohlcv_data(
                symbol, timeframe, limit=1000, since=current_since
            )
            
            if batch_data.empty or len(batch_data) < 1000:
                all_data.append(batch_data)
                break
            
            all_data.append(batch_data)
            current_since = int(batch_data.index[-1].timestamp() * 1000) + 1
            
            # Rate limiting - 减少延迟提升性能
            await asyncio.sleep(0.05)  # 减少到50ms
        
        if all_data:
            combined_df = pd.concat(all_data, axis=0).drop_duplicates()
            combined_df = combined_df.sort_index()
            
            # Ensure we only get the requested days
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            combined_df = combined_df[combined_df.index >= start_date]
            
            logger.info(f"Fetched {len(combined_df)} days of historical data for {symbol}")
            return combined_df
        
        return pd.DataFrame()
    
    async def fetch_multiple_symbols(self, symbols: List[str], days: int = 365, 
                                   timeframe: str = '1d') -> Dict[str, pd.DataFrame]:
        """
        Fetch historical data for multiple symbols concurrently
        
        Args:
            symbols: List of trading symbols
            days: Number of days of historical data
            timeframe: Data timeframe
            
        Returns:
            Dictionary mapping symbols to their DataFrame data
        """
        async def fetch_symbol_data(symbol: str) -> Tuple[str, pd.DataFrame]:
            try:
                data = await self.fetch_historical_data(symbol, days, timeframe)
                return symbol, data
            except Exception as e:
                logger.error(f"Failed to fetch data for {symbol}: {e}")
                return symbol, pd.DataFrame()
        
        # Process symbols in batches to respect rate limits
        batch_size = 5
        all_results = {}
        
        for i in range(0, len(symbols), batch_size):
            batch = symbols[i:i + batch_size]
            tasks = [fetch_symbol_data(symbol) for symbol in batch]
            
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in batch_results:
                if isinstance(result, tuple):
                    symbol, data = result
                    all_results[symbol] = data
                else:
                    logger.error(f"Error in batch processing: {result}")
            
            # Delay between batches  
            if i + batch_size < len(symbols):
                await asyncio.sleep(0.05)  # 减少到50ms
            
            logger.info(f"Processed batch {i//batch_size + 1}/{(len(symbols) + batch_size - 1)//batch_size}")
        
        return all_results
    
    def calculate_log_returns(self, prices: pd.Series) -> pd.Series:
        """Calculate logarithmic returns"""
        return np.log(prices / prices.shift(1))
    
    def calculate_volatility(self, returns: pd.Series, window: int = 252) -> pd.Series:
        """Calculate rolling annualized volatility"""
        return returns.rolling(window).std() * np.sqrt(252)
    
    def process_market_data(self, data: pd.DataFrame) -> Dict:
        """
        Process raw OHLCV data into format suitable for indicator calculation
        
        Args:
            data: Raw OHLCV DataFrame
            
        Returns:
            Dictionary with processed data arrays
        """
        if data.empty:
            return {
                'open': np.array([]),
                'high': np.array([]),
                'low': np.array([]),
                'close': np.array([]),
                'volume': np.array([]),
                'returns': np.array([]),
                'volatility': np.array([])
            }
        
        # Calculate additional metrics
        returns = self.calculate_log_returns(data['close'])
        volatility = self.calculate_volatility(returns)
        
        processed_data = {
            'open': data['open'].values,
            'high': data['high'].values,
            'low': data['low'].values,
            'close': data['close'].values,
            'volume': data['volume'].values,
            'returns': returns.values,
            'volatility': volatility.values,
            'datetime': data.index
        }
        
        return processed_data
    
    async def store_indicators_to_redis(self, symbol: str, indicators: Dict, timeframe: str = '1d'):
        """
        Store calculated indicators to Redis for caching with timeframe support

        Args:
            symbol: Trading symbol
            indicators: Dictionary of calculated indicators
            timeframe: Data timeframe for cache key
        """
        try:
            key = f"tet_indicators:{timeframe}:{symbol}"
            
            # Convert numpy arrays to lists for JSON serialization
            serializable_indicators = {}
            for name, values in indicators.items():
                if isinstance(values, np.ndarray):
                    # Handle NaN values
                    values_list = [None if np.isnan(x) else float(x) for x in values]
                    serializable_indicators[name] = values_list
                elif isinstance(values, pd.DatetimeIndex):
                    serializable_indicators[name] = [ts.isoformat() for ts in values]
                else:
                    serializable_indicators[name] = values
            
            # Add timestamp
            serializable_indicators['updated_at'] = datetime.now().isoformat()
            
            await self.redis_client.setex(
                key, 3600 * 24,  # 24 hour expiry
                json.dumps(serializable_indicators)
            )
            
            logger.info(f"Stored indicators for {symbol} to Redis")
            
        except Exception as e:
            logger.error(f"Failed to store indicators for {symbol}: {e}")
    
    async def load_indicators_from_redis(self, symbol: str, timeframe: str = '1d') -> Optional[Dict]:
        """
        Load cached indicators from Redis with timeframe support

        Args:
            symbol: Trading symbol
            timeframe: Data timeframe for cache key

        Returns:
            Dictionary of indicators or None if not cached
        """
        try:
            key = f"tet_indicators:{timeframe}:{symbol}"
            cached_data = await self.redis_client.get(key)
            
            if cached_data:
                indicators = json.loads(cached_data)
                
                # Convert back to numpy arrays
                for name, values in indicators.items():
                    if isinstance(values, list) and name != 'datetime':
                        # Convert None back to NaN
                        numpy_array = np.array([np.nan if x is None else x for x in values])
                        indicators[name] = numpy_array
                    elif name == 'datetime':
                        indicators[name] = pd.to_datetime(values)
                
                logger.info(f"Loaded cached indicators for {symbol}")
                return indicators
            
        except Exception as e:
            logger.error(f"Failed to load indicators for {symbol}: {e}")
        
        return None
    
    def get_optimal_timeframe_for_days(self, days: int) -> str:
        """
        Get optimal timeframe based on analysis period
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Optimal timeframe string
        """
        if days <= 1:
            return '15m'  # 15 minutes for intraday
        elif days <= 7:
            return '1h'   # 1 hour for weekly
        elif days <= 30:
            return '4h'   # 4 hours for monthly
        else:
            return '1d'   # Daily for longer periods
    
    async def get_benchmark_data(self, benchmark_symbol: str = "BTC/USDT", 
                               days: int = 365, timeframe: Optional[str] = None) -> pd.DataFrame:
        """
        Get benchmark data (default: BTC/USDT)
        
        Args:
            benchmark_symbol: Symbol to use as benchmark
            days: Number of days of data
            timeframe: Optional timeframe override
            
        Returns:
            DataFrame with benchmark data
        """
        if timeframe is None:
            timeframe = self.get_optimal_timeframe_for_days(days)
        
        return await self.fetch_historical_data(benchmark_symbol, days, timeframe)
    
    def align_data_with_benchmark(self, stock_data: pd.DataFrame, 
                                benchmark_data: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Align stock and benchmark data to same time periods
        
        Args:
            stock_data: Stock OHLCV data
            benchmark_data: Benchmark OHLCV data
            
        Returns:
            Tuple of aligned stock and benchmark DataFrames
        """
        # Find common date range
        common_dates = stock_data.index.intersection(benchmark_data.index)
        
        if len(common_dates) == 0:
            logger.warning("No common dates found between stock and benchmark")
            return pd.DataFrame(), pd.DataFrame()
        
        aligned_stock = stock_data.loc[common_dates].sort_index()
        aligned_benchmark = benchmark_data.loc[common_dates].sort_index()
        
        logger.info(f"Aligned data to {len(common_dates)} common dates")
        
        return aligned_stock, aligned_benchmark

async def test_data_processor():
    """Test function for data processor"""
    logger.info("Testing CryptoDataProcessor...")
    
    async with CryptoDataProcessor() as processor:
        # Test single symbol fetch
        btc_data = await processor.fetch_historical_data("BTC/USDT", days=30)
        logger.info(f"BTC data shape: {btc_data.shape}")
        
        # Test multiple symbols fetch
        symbols = ["BTC/USDT", "ETH/USDT"]
        multi_data = await processor.fetch_multiple_symbols(symbols, days=30)
        
        for symbol, data in multi_data.items():
            if not data.empty:
                processed = processor.process_market_data(data)
                logger.info(f"{symbol} processed data keys: {processed.keys()}")
                
                # Test Redis storage with timeframe
                await processor.store_indicators_to_redis(symbol, processed, "1d")

                # Test Redis loading with timeframe
                loaded_data = await processor.load_indicators_from_redis(symbol, "1d")
                if loaded_data:
                    logger.info(f"Successfully loaded cached data for {symbol}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(test_data_processor())