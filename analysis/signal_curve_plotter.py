"""
Plot signal and indicator curves for a symbol and timeframe.

Supports reading from Redis-based history (tet:signal_history:{tf}:{symbol})
or from CSV files produced by FileBackend (assets/data/signals/{tf}/{symbol}.csv).
"""

import argparse
import asyncio
import json
import os
from typing import List, Dict, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def load_from_csv(base_dir: str, timeframe: str, symbol: str) -> Optional[pd.DataFrame]:
    path = os.path.join(base_dir, "signals", timeframe, f"{symbol.replace('/', '_')}.csv")
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path)
    # Ensure timestamp is datetime
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    return df


async def load_from_redis(redis_url: str, timeframe: str, symbol: str, limit: int = 500) -> Optional[pd.DataFrame]:
    try:
        import redis.asyncio as redis
    except Exception:
        return None
    client = await redis.from_url(redis_url)
    key = f"tet:signal_history:{timeframe}:{symbol.replace('/', '_')}"
    # Fetch latest N entries using reverse range by index
    # Redis does not support reverse range with scores easily; we fetch all and slice
    try:
        entries = await client.zrange(key, 0, -1)
        # keep only last `limit`
        entries = entries[-limit:]
        records: List[Dict] = []
        for e in entries:
            try:
                rec = json.loads(e.decode("utf-8"))
                records.append(rec)
            except Exception:
                continue
        await client.aclose()
        if not records:
            return None
        df = pd.DataFrame(records)
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df
    except Exception:
        try:
            await client.aclose()
        except Exception:
            pass
        return None


def plot_curves(df: pd.DataFrame, symbol: str, timeframe: str, out_path: Optional[str] = None) -> None:
    df = df.sort_values("timestamp")
    ts = df["timestamp"]
    price = df.get("current_price", pd.Series(index=df.index, dtype=float))
    anchored = df.get("anchored_trend", pd.Series(index=df.index, dtype=float))
    emotion = df.get("emotion_index", pd.Series(index=df.index, dtype=float))
    timing = df.get("timing_indicator", pd.Series(index=df.index, dtype=float))
    signal_type = df.get("signal_type", pd.Series(index=df.index, dtype=str))

    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
    fig.suptitle(f"{symbol} - {timeframe} Signals")

    # Price with markers
    axes[0].plot(ts, price, color="black", label="Price")
    # Mark BUY/SELL
    buy_mask = signal_type.isin(["BUY", "STRONG_BUY"]) if signal_type is not None else None
    sell_mask = signal_type.isin(["SELL", "STRONG_SELL"]) if signal_type is not None else None
    if buy_mask is not None:
        axes[0].scatter(ts[buy_mask], price[buy_mask], marker="^", color="green", label="BUY", s=40)
    if sell_mask is not None:
        axes[0].scatter(ts[sell_mask], price[sell_mask], marker="v", color="red", label="SELL", s=40)
    axes[0].legend(loc="upper left")
    axes[0].set_ylabel("Price")

    # Anchored trend
    axes[1].plot(ts, anchored, color="blue", label="Anchored Trend")
    axes[1].axhline(0.5, color="gray", linestyle="--", linewidth=0.8)
    axes[1].axhline(-0.5, color="gray", linestyle="--", linewidth=0.8)
    axes[1].legend(loc="upper left")
    axes[1].set_ylabel("Anchored")

    # Emotion index
    axes[2].plot(ts, emotion, color="purple", label="Emotion Index")
    axes[2].axhline(0.5, color="gray", linestyle="--", linewidth=0.8)
    axes[2].axhline(-0.5, color="gray", linestyle="--", linewidth=0.8)
    axes[2].legend(loc="upper left")
    axes[2].set_ylabel("Emotion")

    # Timing indicator
    axes[3].plot(ts, timing, color="orange", label="Timing Indicator")
    axes[3].axhline(1.0, color="gray", linestyle="--", linewidth=0.8)
    axes[3].axhline(-1.0, color="gray", linestyle="--", linewidth=0.8)
    axes[3].legend(loc="upper left")
    axes[3].set_ylabel("Timing")
    axes[3].set_xlabel("Time")

    plt.tight_layout()
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        plt.savefig(out_path)
    else:
        plt.show()


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--timeframe", default="15m")
    parser.add_argument("--backend", choices=["redis", "csv"], default="redis")
    parser.add_argument("--redis-url", default=os.getenv("SIGNAL_DB", "redis://localhost:6388/2"))
    parser.add_argument("--base-dir", default=os.path.join("assets", "data"))
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--out", default=os.path.join("backtest", "plots", "signal_curve.png"))
    args = parser.parse_args()

    df: Optional[pd.DataFrame]
    if args.backend == "csv":
        df = load_from_csv(args.base_dir, args.timeframe, args.symbol)
    else:
        df = await load_from_redis(args.redis_url, args.timeframe, args.symbol, args.limit)

    if df is None or df.empty:
        print("No data found for given parameters.")
        return

    plot_curves(df, args.symbol, args.timeframe, out_path=args.out)


if __name__ == "__main__":
    asyncio.run(main())

