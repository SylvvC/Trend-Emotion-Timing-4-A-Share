"""
Funding rate data updater service.
Mirrors the structure of oi_data_updater.py and stores results in Redis DB 2.
"""

import asyncio
from datetime import datetime, timedelta
import json
import logging
import os
import sys
import time

import aiohttp
import ccxt.async_support as ccxt
import redis.asyncio as redis

# Add project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from core.config import DEFAULT_SYMBOLS
except ImportError:
    DEFAULT_SYMBOLS = [
        "BTC/USDT",
        "ETH/USDT",
        "BNB/USDT",
        "XRP/USDT",
        "ADA/USDT",
        "SOL/USDT",
        "DOGE/USDT",
        "DOT/USDT",
        "UNI/USDT",
        "LINK/USDT",
    ]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


class FundingRateUpdater:
    def __init__(self):
        self.update_interval = 600  # 10-minute update cadence
        self.symbols = DEFAULT_SYMBOLS
        self.redis_db = 2  # Shared Redis logical DB for market analytics
        self.history_hours = 72  # Look back 3 days per refresh
        self.retention_hours = 168  # Keep one week of data
        self.fetch_limit = 200

        # Binance API configuration (environment overrides)
        self.api_key = os.environ.get("BN_API_KEY", "")
        self.api_secret = os.environ.get("BN_API_SECRET", "")
        self.http_proxy = os.environ.get("HTTP_PROXY", "")
        self.https_proxy = os.environ.get("HTTPS_PROXY", "")

    async def create_exchange(self):
        session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False))

        exchange_config = {
            "apiKey": self.api_key,
            "secret": self.api_secret,
            "aiohttp_proxy": self.http_proxy,
            "aiohttpClient": session,
            "rateLimit": 1200,
            "enableRateLimit": True,
            "options": {
                "defaultType": "future",
                "adjustForTimeDifference": True,
            },
        }

        exchange = ccxt.binance(exchange_config)
        return session, exchange

    async def fetch_funding_rates(self, exchange, symbol, redis_client):
        """
        Fetch funding rate history for a symbol and store in Redis.
        """
        redis_key = f"funding_rate:{symbol}"
        since_time = datetime.utcnow() - timedelta(hours=self.history_hours)
        since_ms = int(since_time.timestamp() * 1000)

        try:
            entries = await exchange.fetch_funding_rate_history(
                symbol=symbol,
                since=since_ms,
                limit=self.fetch_limit,
            )
        except Exception as exc:
            logger.error(f"{symbol}: failed to fetch funding rate history: {exc}")
            return False

        if not entries:
            logger.info(f"{symbol}: funding rate history empty for requested window")
            return True

        # Store each entry in a sorted set keyed by event timestamp
        stored = 0
        for entry in entries:
            timestamp = entry.get("timestamp")
            if timestamp is None:
                continue
            payload = json.dumps(entry, default=str)
            await redis_client.zadd(redis_key, {payload: timestamp})
            stored += 1

        # Retain only the configured history window
        cutoff = int((datetime.utcnow() - timedelta(hours=self.retention_hours)).timestamp() * 1000)
        await redis_client.zremrangebyscore(redis_key, 0, cutoff)

        logger.info(f"{symbol}: funding rate updated with {stored} records")
        return True

    async def update_all_symbols(self, exchange, redis_client):
        tasks = [self.fetch_funding_rates(exchange, symbol, redis_client) for symbol in self.symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        success = 0
        for symbol, result in zip(self.symbols, results):
            if result is True:
                success += 1
            elif isinstance(result, Exception):
                logger.error(f"{symbol}: unhandled exception {result}")

        logger.info(f"Funding rate update summary: {success}/{len(self.symbols)} succeeded")
        return success

    async def run_continuous(self):
        session, exchange = await self.create_exchange()
        redis_client = await redis.from_url(f"redis://localhost:6388/{self.redis_db}")

        logger.info("Funding rate updater started")
        logger.info(f"Update interval: {self.update_interval}s")
        logger.info(f"Symbols tracked: {len(self.symbols)}")
        logger.info(f"History lookback: {self.history_hours}h; retention: {self.retention_hours}h")

        try:
            while True:
                loop_start = time.time()
                try:
                    await self.update_all_symbols(exchange, redis_client)
                except Exception as exc:
                    logger.error(f"Funding rate loop error: {exc}")
                    await asyncio.sleep(60)

                elapsed = time.time() - loop_start
                wait_time = max(0, self.update_interval - elapsed)
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
        except KeyboardInterrupt:
            logger.info("Funding rate updater stopping on interrupt")
        finally:
            await exchange.close()
            await session.close()
            await redis_client.aclose()
            logger.info("Funding rate updater stopped")


async def main():
    import argparse

    parser = argparse.ArgumentParser(description="TET funding rate updater")
    parser.add_argument("--interval", type=int, default=600, help="Update interval seconds (default 600)")
    parser.add_argument("--history-hours", type=int, default=72, help="History lookback hours (default 72)")
    parser.add_argument("--retention-hours", type=int, default=168, help="Retention window hours (default 168)")
    parser.add_argument("--limit", type=int, default=200, help="Max funding records per fetch (default 200)")

    args = parser.parse_args()

    updater = FundingRateUpdater()

    if args.interval != updater.update_interval:
        updater.update_interval = args.interval
    if args.history_hours != updater.history_hours:
        updater.history_hours = args.history_hours
    if args.retention_hours != updater.retention_hours:
        updater.retention_hours = args.retention_hours
    if args.limit != updater.fetch_limit:
        updater.fetch_limit = args.limit

    logger.info(
        "Funding rate updater configuration: "
        f"interval={updater.update_interval}s, "
        f"history={updater.history_hours}h, "
        f"retention={updater.retention_hours}h, "
        f"limit={updater.fetch_limit}"
    )

    await updater.run_continuous()


if __name__ == "__main__":
    asyncio.run(main())
