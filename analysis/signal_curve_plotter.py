"""
Plot signal and indicator curves for one or more symbols and a timeframe.

Supports reading from Redis-based history (tet:signal_history:{tf}:{symbol})
or from CSV files produced by FileBackend (assets/data/signals/{tf}/{symbol}.csv).

Enhancements:
- Can generate plots for .env DEFAULT_SYMBOLS (via core.config) in batch.
- When plotting multiple symbols, treats `--out` as an output directory and
  writes one file per symbol named by the symbol (e.g., BTC_USDT.png).
"""
import sys
import os
# Add the project root directory to the path
current_dir = os.path.dirname(os.path.abspath(__file__))  # analysis/
project_root = os.path.dirname(current_dir)  # trend_emotion_timing/
sys.path.insert(0, project_root)
import argparse
import asyncio
import json
import os
from typing import List, Dict, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    # Load defaults and Redis URL from unified config (respects .env)
    from core.config import config as tet_config
    from core.config import DEFAULT_SYMBOLS as TET_DEFAULT_SYMBOLS
except Exception as e:
    print(f"Warning: Could not import config: {e}")
    tet_config = None
    TET_DEFAULT_SYMBOLS = []

def load_default_symbols() -> List[str]:
    """Load default symbols from environment or core.config fallback.

    Priority:
    1) Environment variable DEFAULT_SYMBOLS (comma-separated)
    2) core.config.DEFAULT_SYMBOLS
    3) Reasonable crypto defaults
    """
    raw = os.getenv("DEFAULT_SYMBOLS")
    if raw:
        parts = [s.strip() for s in raw.split(",") if s.strip()]
        if parts:
            return parts

    if TET_DEFAULT_SYMBOLS:
        return list(TET_DEFAULT_SYMBOLS)

    # Fallback defaults (only used if config import fails)
    return [
        "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT",
        "ADA/USDT", "DOGE/USDT", "DOT/USDT", "AVAX/USDT",
        "LINK/USDT"
    ]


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
    parser.add_argument("--symbol", help="Single symbol (e.g., BTC/USDT) or ALL/DEFAULT", required=False)
    parser.add_argument("--symbols", help="Comma-separated symbols; overrides --symbol", required=False)
    parser.add_argument("--timeframe", default="15m")
    parser.add_argument("--backend", choices=["redis", "csv"], default="redis")
    # Prefer config.signal_db if available; fallback to env or localhost
    default_signal_db = (
        tet_config.signal_db if tet_config is not None else os.getenv("SIGNAL_DB", "redis://localhost:6388/2")
    )
    parser.add_argument("--redis-url", default=default_signal_db)
    parser.add_argument("--base-dir", default=os.path.join("assets", "data"))
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument(
        "--out",
        default=os.path.join("backtest", "plots", "signal_curve.png"),
        help="Output file path (single) or directory (batch). In batch, files are named by symbol."
    )
    args = parser.parse_args()

    # Resolve symbols to process
    symbols: List[str] = []
    if args.symbols:
        tokens = [s.strip() for s in args.symbols.split(",") if s.strip()]
        if len(tokens) == 1 and tokens[0].upper() in {"ALL", "DEFAULT", "*"}:
            symbols = load_default_symbols()
        else:
            symbols = tokens
    elif args.symbol:
        if args.symbol.upper() in {"ALL", "DEFAULT", "*"}:
            symbols = load_default_symbols()
        else:
            symbols = [args.symbol]
    else:
        # No symbol specified: use defaults
        symbols = load_default_symbols()

    # Determine output directory/file behavior
    out_is_file = args.out.lower().endswith(".png")
    if len(symbols) > 1:
        # Batch mode: treat --out as directory; if file provided, use its directory
        out_dir = os.path.dirname(args.out) if out_is_file else args.out
        if not out_dir:
            out_dir = os.path.join("backtest", "plots")
        os.makedirs(out_dir, exist_ok=True)
    else:
        # Single: allow file or directory
        if out_is_file:
            out_dir = os.path.dirname(args.out)
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
        else:
            out_dir = args.out
            os.makedirs(out_dir, exist_ok=True)

    # Process each symbol
    processed = 0
    for sym in symbols:
        if args.backend == "csv":
            df = load_from_csv(args.base_dir, args.timeframe, sym)
        else:
            df = await load_from_redis(args.redis_url, args.timeframe, sym, args.limit)

        if df is None or df.empty:
            print(f"No data for {sym} ({args.backend}, tf={args.timeframe}). Skipped.")
            continue

        # Compute output path
        sym_name = sym.replace("/", "_")
        if len(symbols) > 1:
            out_path = os.path.join(out_dir, f"{sym_name}.png")
        else:
            if out_is_file:
                out_path = args.out
            else:
                out_path = os.path.join(out_dir, f"{sym_name}.png")

        plot_curves(df, sym, args.timeframe, out_path=out_path)
        print(f"Saved plot: {out_path}")
        processed += 1

    if processed == 0:
        print("No plots generated: no data found for requested symbols.")
        return
    print(f"Generated {processed} plot(s) to directory: {out_dir}")


if __name__ == "__main__":
    asyncio.run(main())
