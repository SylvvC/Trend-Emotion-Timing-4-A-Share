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
import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

# Add core directory to Python path
core_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, core_dir)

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
                'recvWindow': 10000,  # 澧炲姞鎺ユ敹绐楀彛鍒?0绉?
                'timeDifference': 0   # 鍒濆鏃堕棿宸负0
            },
            'timeout': 30000,
        })
        
        # 鍚屾鏃堕棿骞舵洿鏂伴厤缃?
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
                cleanup_tasks.append(self.redis_client.aclose())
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
            
            # Rate limiting - 鍑忓皯寤惰繜鎻愬崌鎬ц兘
            await asyncio.sleep(0.05)  # 鍑忓皯鍒?0ms
        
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
                await asyncio.sleep(0.05)  # 鍑忓皯鍒?0ms
            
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

    # Enhanced data fetching methods for TET indicators
    async def fetch_enhanced_data_for_indicators(self, symbol: str, timeframe: str = '1d',
                                               days: int = 30, enable_enhanced: bool = False) -> Dict:
        """
        Fetch comprehensive data for enhanced TET indicators including OI, liquidation, and orderbook data

        Args:
            symbol: Trading symbol (e.g., 'BTC/USDT')
            timeframe: OHLCV timeframe
            days: Number of days of historical data
            enable_enhanced: Whether to fetch enhanced data (default: False)

        Returns:
            Dictionary containing all data types for enhanced indicator calculation
        """
        # Fetch standard OHLCV data
        ohlcv_data = await self.fetch_historical_data(symbol, days, timeframe)
        processed_ohlcv = self.process_market_data(ohlcv_data)

        # Initialize enhanced data with empty defaults
        oi_data = {'timestamps': np.array([]), 'values': np.array([]), 'count': 0}
        liquidation_data = {
            'long': {'timestamps': np.array([]), 'values': np.array([])},
            'short': {'timestamps': np.array([]), 'values': np.array([])},
            'cascades': [],
            'timestamps': np.array([]),
            'total_long': 0,
            'total_short': 0
        }
        order_flow_data = {
            'depth_0': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
            'depth_1': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
            'depth_2': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
            'timestamps': np.array([]),
            'current_prices': np.array([])
        }

        # Fetch enhanced data only if enabled
        if enable_enhanced:
            # Convert symbol format for crypto-specific data
            # OI data uses format with slash (BTC/USDT)
            # Liquidation and OrderBook use format without slash (BTCUSDT)
            oi_symbol = symbol.upper()  # Keep slash for OI data
            binance_symbol = symbol.replace('/', '').upper()  # Remove slash for other data

            # Fetch enhanced data from independent services
            oi_data = await self.fetch_oi_data_for_calculation(oi_symbol, days)
            liquidation_data = await self.fetch_liquidation_data_for_calculation(binance_symbol, days)
            order_flow_data = await self.fetch_order_flow_data_for_calculation(binance_symbol, days)

            logger.info(f"Enhanced data fetched for {symbol}: OI({len(oi_data.get('timestamps', []))}), Liquidation({len(liquidation_data.get('timestamps', []))})")
        else:
            logger.debug(f"Enhanced data disabled for {symbol}, using empty data structures")

        enhanced_data = {
            'ohlcv': processed_ohlcv,
            'oi': oi_data,
            'liquidation': liquidation_data,
            'order_flow': order_flow_data,
            'symbol': symbol,
            'binance_symbol': symbol.replace('/', '').upper() if enable_enhanced else '',
            'timeframe': timeframe,
            'days': days,
            'enhanced_enabled': enable_enhanced
        }

        if enable_enhanced:
            logger.info(f"Fetched enhanced data for {symbol}: OHLCV({len(ohlcv_data)}), OI({len(oi_data.get('timestamps', []))}), Liquidation({len(liquidation_data.get('timestamps', []))})")
        else:
            logger.info(f"Fetched standard data for {symbol}: OHLCV({len(ohlcv_data)}) - enhanced features disabled")

        return enhanced_data

    async def fetch_oi_data_for_calculation(self, symbol: str, days: int = 7) -> Dict:
        """
        Fetch Open Interest data from Redis (populated by oi_data_updater.py)

        Args:
            symbol: Binance symbol format (e.g., 'BTCUSDT')
            days: Number of days of OI data

        Returns:
            Dictionary with OI data arrays
        """
        try:
            # Connect to OI database (DB 0)
            oi_redis = await redis.from_url('redis://localhost:6388/0')

            # Calculate time range
            end_time = int(datetime.now().timestamp() * 1000)
            start_time = int((datetime.now() - timedelta(days=days)).timestamp() * 1000)

            # Fetch OI data from Redis
            oi_key = f"open_interest:{symbol}"
            oi_raw_data = await oi_redis.zrangebyscore(
                oi_key, start_time, end_time, withscores=True
            )

            await oi_redis.aclose()

            # Process OI data
            timestamps = []
            oi_values = []

            for data_str, timestamp in oi_raw_data:
                try:
                    oi_record = eval(data_str.decode('utf-8'))  # Convert string back to dict
                    timestamps.append(int(timestamp))
                    # Use the correct field name from the data structure
                    oi_values.append(float(oi_record['openInterestValue']))
                except Exception as e:
                    logger.warning(f"Error parsing OI data: {e}")
                    continue

            oi_data = {
                'timestamps': np.array(timestamps),
                'values': np.array(oi_values),
                'count': len(oi_values)
            }

            logger.debug(f"Fetched {len(oi_values)} OI records for {symbol}")
            return oi_data

        except Exception as e:
            logger.error(f"Error fetching OI data for {symbol}: {e}")
            return {'timestamps': np.array([]), 'values': np.array([]), 'count': 0}

    async def fetch_liquidation_data_for_calculation(self, symbol: str, hours: int = 48) -> Dict:
        """
        Fetch liquidation data from Redis (populated by liquidation_websocket.py)

        Args:
            symbol: Binance symbol format (e.g., 'BTCUSDT')
            hours: Number of hours of liquidation data

        Returns:
            Dictionary with long and short liquidation data
        """
        try:
            # Connect to liquidation database (DB 1)
            liq_redis = await redis.from_url('redis://localhost:6388/1')

            # Calculate time range
            end_time = int(datetime.now().timestamp() * 1000)
            start_time = int((datetime.now() - timedelta(hours=hours)).timestamp() * 1000)

                        # Prefer minute-aggregated liquidation data prepared by services/liquidation_websocket.py
            long_key = f"liquidation_long:{symbol}"
            short_key = f"liquidation_short:{symbol}"

            long_raw = await liq_redis.zrange(long_key, 0, -1, withscores=True)
            short_raw = await liq_redis.zrange(short_key, 0, -1, withscores=True)

            def _filter_aggregated(raw):
                ts_list = []
                val_list = []
                for member, score in raw:
                    try:
                        minute_ts = int(member.decode('utf-8')) if isinstance(member, (bytes, bytearray)) else int(member)
                        if start_time <= minute_ts <= end_time:
                            ts_list.append(minute_ts)
                            val_list.append(float(score))
                    except Exception as e:
                        logger.warning(f"Error parsing aggregated liquidation entry: {e}")
                        continue
                return ts_list, val_list

            long_timestamps, long_values = _filter_aggregated(long_raw)
            short_timestamps, short_values = _filter_aggregated(short_raw)

            # Fallback: if aggregated keys are empty (service not running), use raw event stream keyed by timestamp score
            if len(long_values) == 0 and len(short_values) == 0:
                liquidation_key = f"liquidation:{symbol}"
                all_liquidation_data = await liq_redis.zrangebyscore(
                    liquidation_key, start_time, end_time, withscores=True
                )

                long_timestamps = []
                long_values = []
                short_timestamps = []
                short_values = []

                for liq_str, timestamp in all_liquidation_data:
                    try:
                        liq_record = eval(liq_str.decode('utf-8'))  # Parse liquidation record
                        side = liq_record['o']['S']  # Get side from order data
                        price = float(liq_record['o']['ap'])  # Average price
                        quantity = float(liq_record['o']['q'])  # Quantity
                        value = price * quantity  # Calculate liquidation value

                        if side == 'SELL':  # Long liquidation
                            long_timestamps.append(int(timestamp))
                            long_values.append(value)
                        elif side == 'BUY':  # Short liquidation
                            short_timestamps.append(int(timestamp))
                            short_values.append(value)
                    except Exception as e:
                        logger.warning(f"Error parsing liquidation data: {e}")
                        continue

            await liq_redis.aclose()

            liquidation_data = {
                'long': {
                    'timestamps': np.array(long_timestamps),
                    'values': np.array(long_values)
                },
                'short': {
                    'timestamps': np.array(short_timestamps),
                    'values': np.array(short_values)
                },
                'timestamps': np.array(sorted(set(long_timestamps + short_timestamps))),
                'total_long': sum(long_values),
                'total_short': sum(short_values)
            }

            logger.debug(f"Fetched liquidation data for {symbol}: {len(long_values)} long, {len(short_values)} short")
            return liquidation_data

        except Exception as e:
            logger.error(f"Error fetching liquidation data for {symbol}: {e}")
            return {
                'long': {'timestamps': np.array([]), 'values': np.array([])},
                'short': {'timestamps': np.array([]), 'values': np.array([])},
                'cascades': [],
                'timestamps': np.array([]),
                'total_long': 0,
                'total_short': 0
            }

    async def fetch_order_flow_data_for_calculation(self, symbol: str, hours: int = 2) -> Dict:
        """
        Fetch order flow data from Redis (populated by orderbook_websocket.py)

        Args:
            symbol: Binance symbol format (e.g., 'BTCUSDT')
            hours: Number of hours of orderbook data

        Returns:
            Dictionary with order flow signals for different depth ranges
        """
        try:
            # Connect to orderbook database (DB 3)
            ob_redis = await redis.from_url('redis://localhost:6388/3')

            # Calculate time range
            end_time = int(datetime.now().timestamp())
            start_time = int((datetime.now() - timedelta(hours=hours)).timestamp())

            # Fetch orderbook signals for different depth ranges
            order_flow_data = {
                'depth_0': {'timestamps': [], 'buy_volume': [], 'sell_volume': [], 'pressure': []},
                'depth_1': {'timestamps': [], 'buy_volume': [], 'sell_volume': [], 'pressure': []},
                'depth_2': {'timestamps': [], 'buy_volume': [], 'sell_volume': [], 'pressure': []},
                'timestamps': [],
                'current_prices': []
            }

            all_timestamps = set()

            # Fetch data for each depth range
            for depth_idx in range(3):
                signal_key = f"orderbook_signals:{symbol}:depth_{depth_idx}"
                raw_data = await ob_redis.zrangebyscore(
                    signal_key, start_time, end_time, withscores=True
                )

                depth_key = f"depth_{depth_idx}"

                for signal_str, timestamp in raw_data:
                    try:
                        signal_data = json.loads(signal_str.decode('utf-8'))

                        order_flow_data[depth_key]['timestamps'].append(int(timestamp))
                        order_flow_data[depth_key]['buy_volume'].append(float(signal_data['buy_volume']))
                        order_flow_data[depth_key]['sell_volume'].append(float(signal_data['sell_volume']))
                        order_flow_data[depth_key]['pressure'].append(float(signal_data['pressure']))

                        all_timestamps.add(int(timestamp))

                        if 'current_price' in signal_data:
                            order_flow_data['current_prices'].append(float(signal_data['current_price']))

                    except Exception as e:
                        logger.warning(f"Error parsing orderbook signal: {e}")
                        continue

                # Convert lists to numpy arrays
                order_flow_data[depth_key]['timestamps'] = np.array(order_flow_data[depth_key]['timestamps'])
                order_flow_data[depth_key]['buy_volume'] = np.array(order_flow_data[depth_key]['buy_volume'])
                order_flow_data[depth_key]['sell_volume'] = np.array(order_flow_data[depth_key]['sell_volume'])
                order_flow_data[depth_key]['pressure'] = np.array(order_flow_data[depth_key]['pressure'])

            await ob_redis.close()

            # Global timestamps and metrics
            order_flow_data['timestamps'] = np.array(sorted(all_timestamps))
            order_flow_data['current_prices'] = np.array(order_flow_data['current_prices'])

            logger.debug(f"Fetched order flow data for {symbol}: {len(all_timestamps)} time points")
            return order_flow_data

        except Exception as e:
            logger.error(f"Error fetching order flow data for {symbol}: {e}")
            return {
                'depth_0': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
                'depth_1': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
                'depth_2': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([]), 'pressure': np.array([])},
                'timestamps': np.array([]),
                'current_prices': np.array([])
            }

    async def calculate_aggregated_emotion_signals(self, enhanced_data: Dict) -> Dict:
        """
        Calculate aggregated emotion signals from multiple data sources
        Combines traditional emotion index with order flow and liquidation signals

        Args:
            enhanced_data: Output from fetch_enhanced_data_for_indicators()

        Returns:
            Dictionary with aggregated emotion signals
        """
        try:
            # Extract data components
            ohlcv = enhanced_data['ohlcv']
            order_flow = enhanced_data['order_flow']
            liquidation = enhanced_data['liquidation']

            if len(ohlcv.get('close', [])) == 0:
                return {'signal': 0.0, 'components': {}, 'confidence': 0.0}

            # Calculate order flow emotion signals
            order_flow_signals = []

            # Process each depth range
            for depth_idx in range(3):
                depth_key = f"depth_{depth_idx}"
                depth_data = order_flow.get(depth_key, {})

                if len(depth_data.get('pressure', [])) > 0:
                    # Use recent pressure values (last 10 minutes)
                    recent_pressure = depth_data['pressure'][-10:]
                    avg_pressure = np.mean(recent_pressure)
                    order_flow_signals.append(avg_pressure)

            # Calculate liquidation emotion signal
            liquidation_signal = 0.0
            if liquidation['total_long'] + liquidation['total_short'] > 0:
                # More long liquidations = bearish emotion, more short liquidations = bullish emotion
                liquidation_ratio = (liquidation['total_short'] - liquidation['total_long']) / (liquidation['total_long'] + liquidation['total_short'])
                liquidation_signal = np.tanh(liquidation_ratio)  # Normalize to [-1, 1]

            # Aggregate emotion components
            components = {
                'order_flow_avg': np.mean(order_flow_signals) if order_flow_signals else 0.0,
                'liquidation_emotion': liquidation_signal,
                'cascade_count': len(liquidation.get('cascades', [])),
                'data_quality': min(1.0, len(order_flow_signals) / 3.0)  # Quality based on available depth data
            }

            # Calculate final aggregated signal
            if components['data_quality'] > 0.5:
                # Weight the components: 60% order flow, 40% liquidation
                aggregated_signal = 0.6 * components['order_flow_avg'] + 0.4 * components['liquidation_emotion']
                confidence = components['data_quality']
            else:
                # Fallback to liquidation only if order flow data is insufficient
                aggregated_signal = components['liquidation_emotion']
                confidence = 0.3

            # Apply cascade boost
            if components['cascade_count'] > 0:
                # Amplify signal during cascade periods
                cascade_multiplier = min(2.0, 1.0 + components['cascade_count'] * 0.2)
                aggregated_signal *= cascade_multiplier
                confidence = min(1.0, confidence * 1.2)

            emotion_signals = {
                'signal': float(np.clip(aggregated_signal, -1.0, 1.0)),
                'components': components,
                'confidence': float(confidence)
            }

            logger.debug(f"Calculated aggregated emotion signal: {emotion_signals['signal']:.3f} (confidence: {emotion_signals['confidence']:.3f})")
            return emotion_signals

        except Exception as e:
            logger.error(f"Error calculating aggregated emotion signals: {e}")
            return {'signal': 0.0, 'components': {}, 'confidence': 0.0}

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

