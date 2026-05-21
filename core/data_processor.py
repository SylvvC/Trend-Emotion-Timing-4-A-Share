"""
Data Processing Module for Trend-Emotion-Timing Framework
Handles A-share stock data fetching, processing and caching using AKShare
"""

import asyncio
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

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    logger.warning("AKShare not installed. Run: pip install akshare")


class CryptoDataProcessor:
    """
    Handles A-share stock data fetching, processing and caching using AKShare.
    Class name kept for backward compatibility with existing imports.
    """

    def __init__(self):
        self.redis_client = None

    async def __aenter__(self):
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()

    async def initialize(self):
        """Initialize Redis connection"""
        self.redis_client = await redis.from_url(signal_db)
        logger.info("Data processor initialized successfully")

    async def cleanup(self):
        """Clean up connections"""
        if self.redis_client:
            try:
                await self.redis_client.aclose()
            except Exception as e:
                logger.warning(f"Error closing redis client: {e}")
            self.redis_client = None
        logger.info("Data processor connections closed")

    # ------------------------------------------------------------------
    # Symbol helpers
    # ------------------------------------------------------------------

    def _is_index_symbol(self, symbol: str) -> bool:
        """Return True if symbol is a market index (e.g. 'sh000001', 'sz399006')"""
        return symbol[:2].lower() in ('sh', 'sz') and len(symbol) >= 4

    def _map_timeframe(self, timeframe: str) -> str:
        """Map generic timeframe string to AKShare period convention"""
        mapping = {
            '1d': 'daily', 'daily': 'daily',
            '1w': 'weekly', 'weekly': 'weekly',
            '1M': 'monthly', 'monthly': 'monthly',
            '1h': '60', '4h': '60',  # 4h not natively supported — use 60m
            '30m': '30', '15m': '15',
            '5m': '5', '1m': '1',
            '60': '60', '30': '30', '15': '15', '5': '5', '1': '1',
        }
        return mapping.get(timeframe, 'daily')

    # ------------------------------------------------------------------
    # Data fetching
    # ------------------------------------------------------------------

    async def fetch_ohlcv_data(self, symbol: str, timeframe: str = 'daily',
                               limit: int = 365, since: Optional[int] = None) -> pd.DataFrame:
        """
        Fetch OHLCV data for an A-share stock or index.

        Args:
            symbol: 6-digit stock code ('600519') or index code ('sh000300')
            timeframe: 'daily', '60', '30', '15', '5', '1'
            limit: number of calendar days when since is not given
            since: start timestamp in milliseconds (optional)

        Returns:
            DataFrame with columns [open, high, low, close, volume] and DatetimeIndex
        """
        if not AKSHARE_AVAILABLE:
            logger.error("AKShare not available — cannot fetch data")
            return pd.DataFrame()

        loop = asyncio.get_event_loop()
        end_dt = datetime.now()
        start_dt = datetime.fromtimestamp(since / 1000) if since else end_dt - timedelta(days=limit)
        start_date = start_dt.strftime('%Y%m%d')
        end_date = end_dt.strftime('%Y%m%d')
        ak_period = self._map_timeframe(timeframe)

        try:
            if self._is_index_symbol(symbol):
                df = await self._fetch_index_ohlcv(loop, symbol, start_dt, end_dt)
            elif ak_period in ('daily', 'weekly', 'monthly'):
                df = await self._fetch_stock_ohlcv(loop, symbol, ak_period, start_date, end_date)
            else:
                df = await self._fetch_stock_intraday(loop, symbol, ak_period, start_date, end_date)

            if df is None or df.empty:
                return pd.DataFrame()

            for col in ('open', 'high', 'low', 'close', 'volume'):
                if col not in df.columns:
                    df[col] = np.nan
            df = df[['open', 'high', 'low', 'close', 'volume']].dropna(subset=['close']).sort_index()
            logger.info(f"Fetched {len(df)} records for {symbol} ({timeframe})")
            return df

        except Exception:
            logger.exception(f"Error fetching data for {symbol}")
            return pd.DataFrame()

    async def _fetch_index_ohlcv(self, loop, symbol: str,
                                  start_dt: datetime, end_dt: datetime) -> pd.DataFrame:
        df = await loop.run_in_executor(None, lambda s=symbol: ak.stock_zh_index_daily(symbol=s))
        if df is None or df.empty:
            return pd.DataFrame()
        df['date'] = pd.to_datetime(df['date'])
        df = df[(df['date'] >= start_dt) & (df['date'] <= end_dt)].copy()
        df.rename(columns={'date': 'datetime'}, inplace=True)
        df.set_index('datetime', inplace=True)
        return df

    async def _fetch_stock_ohlcv(self, loop, symbol: str, period: str,
                                  start_date: str, end_date: str) -> pd.DataFrame:
        df = await loop.run_in_executor(
            None,
            lambda s=symbol, p=period, sd=start_date, ed=end_date: ak.stock_zh_a_hist(
                symbol=s, period=p, start_date=sd, end_date=ed, adjust='qfq'
            )
        )
        if df is None or df.empty:
            return pd.DataFrame()
        df.rename(columns={
            '日期': 'datetime', '开盘': 'open', '收盘': 'close',
            '最高': 'high', '最低': 'low', '成交量': 'volume'
        }, inplace=True)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)
        return df

    async def _fetch_stock_intraday(self, loop, symbol: str, period: str,
                                     start_date: str, end_date: str) -> pd.DataFrame:
        df = await loop.run_in_executor(
            None,
            lambda s=symbol, p=period, sd=start_date, ed=end_date: ak.stock_zh_a_hist_min_em(
                symbol=s, period=p,
                start_date=sd + ' 09:30:00',
                end_date=ed + ' 15:00:00',
                adjust='qfq'
            )
        )
        if df is None or df.empty:
            return pd.DataFrame()
        df.rename(columns={
            '时间': 'datetime', '开盘': 'open', '收盘': 'close',
            '最高': 'high', '最低': 'low', '成交量': 'volume'
        }, inplace=True)
        df['datetime'] = pd.to_datetime(df['datetime'])
        df.set_index('datetime', inplace=True)
        return df

    async def fetch_historical_data(self, symbol: str, days: int = 365,
                                    timeframe: str = 'daily') -> pd.DataFrame:
        """
        Fetch historical OHLCV data covering the requested number of calendar days.

        Args:
            symbol: A-share stock code or index code
            days: Number of calendar days of history
            timeframe: Data timeframe

        Returns:
            DataFrame with OHLCV data
        """
        since = int((datetime.now() - timedelta(days=days)).timestamp() * 1000)
        df = await self.fetch_ohlcv_data(symbol, timeframe, limit=days, since=since)
        if not df.empty:
            logger.info(f"Fetched {len(df)} days of historical data for {symbol}")
        return df

    async def fetch_multiple_symbols(self, symbols: List[str], days: int = 365,
                                     timeframe: str = 'daily') -> Dict[str, pd.DataFrame]:
        """
        Fetch historical data for multiple symbols with controlled concurrency.

        Args:
            symbols: List of A-share stock codes
            days: Number of calendar days of history
            timeframe: Data timeframe

        Returns:
            Dictionary mapping symbol to DataFrame
        """
        async def fetch_one(symbol: str) -> Tuple[str, pd.DataFrame]:
            try:
                data = await self.fetch_historical_data(symbol, days, timeframe)
                return symbol, data
            except Exception:
                logger.exception(f"Failed to fetch data for {symbol}")
                return symbol, pd.DataFrame()

        # Process in small batches to avoid hammering AKShare
        batch_size = 5
        all_results: Dict[str, pd.DataFrame] = {}

        for i in range(0, len(symbols), batch_size):
            batch = symbols[i:i + batch_size]
            batch_results = await asyncio.gather(
                *[fetch_one(s) for s in batch], return_exceptions=True
            )
            for result in batch_results:
                if isinstance(result, tuple):
                    sym, data = result
                    all_results[sym] = data
                else:
                    logger.error(f"Error in batch processing: {result}")

            if i + batch_size < len(symbols):
                await asyncio.sleep(0.1)  # brief pause between batches

            logger.info(
                f"Processed batch {i // batch_size + 1}/"
                f"{(len(symbols) + batch_size - 1) // batch_size}"
            )

        return all_results

    # ------------------------------------------------------------------
    # Data processing helpers
    # ------------------------------------------------------------------

    def calculate_log_returns(self, prices: pd.Series) -> pd.Series:
        """Calculate logarithmic returns"""
        return np.log(prices / prices.shift(1))

    def calculate_volatility(self, returns: pd.Series, window: int = 252) -> pd.Series:
        """Calculate rolling annualised volatility"""
        return returns.rolling(window).std() * np.sqrt(252)

    def process_market_data(self, data: pd.DataFrame) -> Dict:
        """
        Process raw OHLCV DataFrame into arrays suitable for TET indicator calculation.

        Returns:
            Dictionary with numpy arrays for open/high/low/close/volume/returns/volatility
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

        returns = self.calculate_log_returns(data['close'])
        volatility = self.calculate_volatility(returns)

        return {
            'open': data['open'].values,
            'high': data['high'].values,
            'low': data['low'].values,
            'close': data['close'].values,
            'volume': data['volume'].values,
            'returns': returns.values,
            'volatility': volatility.values,
            'datetime': data.index
        }

    def get_optimal_timeframe_for_days(self, days: int) -> str:
        """Return appropriate AKShare timeframe for the analysis window"""
        if days <= 1:
            return '60'   # intraday 60-minute
        elif days <= 5:
            return '60'
        else:
            return 'daily'

    # ------------------------------------------------------------------
    # Benchmark helpers
    # ------------------------------------------------------------------

    async def get_benchmark_data(self, benchmark_symbol: str = "sh000300",
                                 days: int = 365, timeframe: Optional[str] = None) -> pd.DataFrame:
        """
        Get benchmark index data. Default benchmark is CSI 300 (sh000300).

        Args:
            benchmark_symbol: AKShare index code (e.g. 'sh000300')
            days: Number of calendar days
            timeframe: Optional timeframe override

        Returns:
            DataFrame with OHLCV data
        """
        if timeframe is None:
            timeframe = self.get_optimal_timeframe_for_days(days)
        return await self.fetch_historical_data(benchmark_symbol, days, timeframe)

    def align_data_with_benchmark(self, stock_data: pd.DataFrame,
                                  benchmark_data: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Align stock and benchmark DataFrames to their common trading dates.

        Returns:
            Tuple (aligned_stock, aligned_benchmark)
        """
        common_dates = stock_data.index.intersection(benchmark_data.index)
        if len(common_dates) == 0:
            logger.warning("No common dates found between stock and benchmark")
            return pd.DataFrame(), pd.DataFrame()
        aligned_stock = stock_data.loc[common_dates].sort_index()
        aligned_benchmark = benchmark_data.loc[common_dates].sort_index()
        logger.info(f"Aligned data to {len(common_dates)} common dates")
        return aligned_stock, aligned_benchmark

    # ------------------------------------------------------------------
    # Redis caching
    # ------------------------------------------------------------------

    async def store_indicators_to_redis(self, symbol: str, indicators: Dict,
                                        timeframe: str = 'daily'):
        """Store calculated TET indicators to Redis with 24-hour TTL"""
        try:
            key = f"tet_indicators:{timeframe}:{symbol}"
            serializable = {}
            for name, values in indicators.items():
                if isinstance(values, np.ndarray):
                    serializable[name] = [None if np.isnan(x) else float(x) for x in values]
                elif isinstance(values, pd.DatetimeIndex):
                    serializable[name] = [ts.isoformat() for ts in values]
                else:
                    serializable[name] = values
            serializable['updated_at'] = datetime.now().isoformat()
            await self.redis_client.setex(key, 3600 * 24, json.dumps(serializable))
            logger.info(f"Stored indicators for {symbol} to Redis")
        except Exception as e:
            logger.error(f"Failed to store indicators for {symbol}: {e}")

    async def load_indicators_from_redis(self, symbol: str,
                                         timeframe: str = 'daily') -> Optional[Dict]:
        """Load cached TET indicators from Redis"""
        try:
            key = f"tet_indicators:{timeframe}:{symbol}"
            cached = await self.redis_client.get(key)
            if cached:
                indicators = json.loads(cached)
                for name, values in indicators.items():
                    if isinstance(values, list) and name != 'datetime':
                        indicators[name] = np.array(
                            [np.nan if x is None else x for x in values]
                        )
                    elif name == 'datetime':
                        indicators[name] = pd.to_datetime(values)
                logger.info(f"Loaded cached indicators for {symbol}")
                return indicators
        except Exception:
            logger.exception(f"Failed to load indicators for {symbol}")
        return None

    # ------------------------------------------------------------------
    # Enhanced data interface (returns empty stubs — A-shares have no
    # perpetual futures, so OI / liquidation / order-flow data do not exist)
    # ------------------------------------------------------------------

    async def fetch_enhanced_data_for_indicators(self, symbol: str, timeframe: str = 'daily',
                                                  days: int = 365,
                                                  enable_enhanced: bool = False) -> Dict:
        """
        Fetch data for TET indicator calculation.

        For A-shares, only OHLCV data is available.  The enhanced fields
        (OI, liquidation, order-flow) are always returned as empty arrays
        so that downstream indicator code requiring those keys does not break.
        """
        if enable_enhanced:
            logger.debug(f"{symbol}: enhanced data (OI/liquidation) not available for A-shares; using OHLCV only")
        ohlcv_data = await self.fetch_historical_data(symbol, days, timeframe)
        processed_ohlcv = self.process_market_data(ohlcv_data)

        empty_oi = {'timestamps': np.array([]), 'values': np.array([]), 'count': 0}
        empty_liq = {
            'long': {'timestamps': np.array([]), 'values': np.array([])},
            'short': {'timestamps': np.array([]), 'values': np.array([])},
            'cascades': [],
            'timestamps': np.array([]),
            'total_long': 0,
            'total_short': 0
        }
        empty_of = {
            'depth_0': {'timestamps': np.array([]), 'buy_volume': np.array([]),
                        'sell_volume': np.array([]), 'pressure': np.array([])},
            'depth_1': {'timestamps': np.array([]), 'buy_volume': np.array([]),
                        'sell_volume': np.array([]), 'pressure': np.array([])},
            'depth_2': {'timestamps': np.array([]), 'buy_volume': np.array([]),
                        'sell_volume': np.array([]), 'pressure': np.array([])},
            'timestamps': np.array([]),
            'current_prices': np.array([])
        }

        logger.info(f"Fetched data for {symbol}: OHLCV({len(ohlcv_data)}) — A-share mode")
        return {
            'ohlcv': processed_ohlcv,
            'oi': empty_oi,
            'liquidation': empty_liq,
            'order_flow': empty_of,
            'symbol': symbol,
            'binance_symbol': '',
            'timeframe': timeframe,
            'days': days,
            'enhanced_enabled': False
        }

    def calculate_aggregated_emotion_signals(self, _enhanced_data: Dict) -> Dict:
        """
        Return a neutral emotion signal placeholder.
        For A-shares there are no order-flow or liquidation signals.
        """
        return {'signal': 0.0, 'components': {}, 'confidence': 0.0}


# Backward-compatible alias
StockDataProcessor = CryptoDataProcessor


async def test_data_processor():
    """Smoke-test the data processor with a known A-share symbol"""
    logger.info("Testing StockDataProcessor (A-shares)...")

    async with CryptoDataProcessor() as processor:
        df = await processor.fetch_historical_data("600519", days=30)
        logger.info(f"600519 (Moutai) data shape: {df.shape}")

        symbols = ["600519", "sh000300"]
        multi = await processor.fetch_multiple_symbols(symbols, days=30)
        for sym, data in multi.items():
            if not data.empty:
                processed = processor.process_market_data(data)
                logger.info(f"{sym} processed keys: {list(processed.keys())}")
