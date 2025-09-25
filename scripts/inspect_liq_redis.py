#!/usr/bin/env python3
"""
Inspect Redis liquidation data to validate long/short distribution.
Summarizes minute-aggregated keys and raw event keys for selected symbols.
Respects .env configuration via core.config; falls back to environment vars.
Environment overrides:
- INSPECT_SYMBOLS or DEFAULT_SYMBOLS: comma-separated list like "BTC/USDT,ETH/USDT,..."
- INSPECT_LIMIT: optional integer cap on number of symbols inspected
"""

import asyncio
from datetime import datetime, timedelta
import json
import sys
import os

try:
    import redis.asyncio as redis
except Exception:
    print("redis.asyncio not available; please install redis>=4.2")
    sys.exit(1)

# Ensure project root is on path so core.config can be imported
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Helper to load symbol list from environment if provided
def load_symbols_from_env(default: list[str]) -> list[str]:
    raw = os.getenv('INSPECT_SYMBOLS') or os.getenv('DEFAULT_SYMBOLS')
    if raw:
        parts = [s.strip() for s in raw.split(',') if s.strip()]
        if parts:
            return parts
    return default

# Try to use core.config which loads .env automatically
try:
    from core.config import config, DEFAULT_SYMBOLS
    DEFAULT_SYMBOLS = load_symbols_from_env(DEFAULT_SYMBOLS)
except Exception:
    # Fallback: construct Redis URL from environment variables (supports .env if loaded externally)
    from dotenv import load_dotenv
    load_dotenv()
    host = os.getenv('REDIS_HOST', 'localhost')
    port = os.getenv('REDIS_PORT', '6388')
    db = os.getenv('LIQ_DB', '1')
    password = os.getenv('REDIS_PASSWORD', '')
    password_part = f":{password}@" if password else ""
    class Dummy:
        liq_db = f"redis://{password_part}{host}:{port}/{db}"
    config = Dummy()
    DEFAULT_SYMBOLS = load_symbols_from_env([
        "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT",
        "ADA/USDT", "DOGE/USDT", "MATIC/USDT", "DOT/USDT",
        "AVAX/USDT", "LINK/USDT"
    ])




async def summarize_liq(liq_url: str, symbols: list[str]) -> None:
    liq = await redis.from_url(liq_url)
    end_ms = int(datetime.now().timestamp() * 1000)
    start_ms_24 = int((datetime.now() - timedelta(hours=24)).timestamp() * 1000)
    start_ms_48 = int((datetime.now() - timedelta(hours=48)).timestamp() * 1000)

    print("--- Aggregated minute keys summary (24h) ---")
    for sym in symbols:
        s = sym.replace('/', '').upper()
        lk = f"liquidation_long:{s}"
        sk = f"liquidation_short:{s}"
        try:
            lr = await liq.zrange(lk, 0, -1, withscores=True)
            sr = await liq.zrange(sk, 0, -1, withscores=True)
        except Exception:
            lr, sr = [], []

        ls = sum(float(score) for member, score in lr if start_ms_24 <= int(member if isinstance(member, int) else int(member.decode('utf-8'))) <= end_ms)
        ss = sum(float(score) for member, score in sr if start_ms_24 <= int(member if isinstance(member, int) else int(member.decode('utf-8'))) <= end_ms)
        ratio = (ss / (ls + ss)) if (ls + ss) > 0 else 0.0
        print(f"{s}: long_total=${ls:,.0f}, short_total=${ss:,.0f}, short_ratio={ratio:.2f}, long_members={len(lr)}, short_members={len(sr)}")

    print("\n--- Raw event keys summary (48h) ---")
    for sym in symbols:
        s = sym.replace('/', '').upper()
        key = f"liquidation:{s}"
        try:
            rows = await liq.zrangebyscore(key, start_ms_48, end_ms, withscores=True)
        except Exception:
            rows = []

        long_sum = 0.0
        short_sum = 0.0
        long_cnt = 0
        short_cnt = 0
        for data, ts in rows:
            try:
                rec = eval(data.decode('utf-8'))
                side = rec['o']['S']
                price = float(rec['o']['ap'])
                qty = float(rec['o']['q'])
                val = price * qty
                if side == 'SELL':
                    long_sum += val
                    long_cnt += 1
                elif side == 'BUY':
                    short_sum += val
                    short_cnt += 1
            except Exception:
                continue
        tot = long_sum + short_sum
        ratio = (short_sum / tot) if tot > 0 else 0.0
        print(f"{s}: long_total=${long_sum:,.0f}, short_total=${short_sum:,.0f}, short_ratio={ratio:.2f}, long_events={long_cnt}, short_events={short_cnt}, raw_events={len(rows)}")

    await liq.aclose()


async def main():
    # Optional limit via env
    limit = os.getenv('INSPECT_LIMIT')
    symbols = DEFAULT_SYMBOLS[:5]
    if limit:
        try:
            n = int(limit)
            if n > 0:
                symbols = symbols[:n]
        except Exception:
            pass
    print(config.liq_db)
    await summarize_liq(config.liq_db, symbols)


if __name__ == '__main__':
    asyncio.run(main())
