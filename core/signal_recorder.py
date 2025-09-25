"""
Async signal recording utilities for Trend-Emotion-Timing framework.

Persists scan summaries and per-symbol signals via pluggable backends
(Redis or filesystem) for later analysis and visualization.
"""

from __future__ import annotations

import asyncio
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Dict, List, Optional, Protocol


@dataclass
class ScanRecord:
    timestamp: str
    timeframe: str
    successful_count: int
    total_symbols: int
    tet_mode: bool
    market_regime_stats: Optional[Dict] = None


@dataclass
class SignalRecord:
    timestamp: str
    symbol: str
    timeframe: str
    # indicators
    anchored_trend: Optional[float] = None
    emotion_index: Optional[float] = None
    timing_indicator: Optional[float] = None
    # classification / signal
    signal_type: Optional[str] = None
    signal_strength: Optional[float] = None
    filtered: Optional[bool] = None
    market_regime: Optional[str] = None
    # market info
    current_price: Optional[float] = None
    # meta flags
    emotion_sign_changed: Optional[bool] = None
    trend_score: Optional[float] = None
    joint_trend: Optional[float] = None
    ratio_trend: Optional[float] = None


class AsyncRecorderBackend(Protocol):
    async def record_scan_summary(self, rec: ScanRecord) -> None: ...
    async def record_signal(self, rec: SignalRecord) -> None: ...
    async def bulk_record_signals(self, recs: List[SignalRecord]) -> None: ...


class RedisBackend:
    """Async Redis-based recorder backend."""

    def __init__(self, redis_client, timeframe: str):
        self.redis = redis_client
        self.timeframe = timeframe

    def _ts(self, iso_ts: str) -> float:
        try:
            return datetime.fromisoformat(iso_ts).timestamp()
        except Exception:
            return datetime.now().timestamp()

    async def record_scan_summary(self, rec: ScanRecord) -> None:
        key = f"tet:scan_history:{self.timeframe}"
        payload = json.dumps(asdict(rec))
        score = self._ts(rec.timestamp)
        try:
            await self.redis.zadd(key, {payload: score})
            await self.redis.setex(f"tet:scan_history:{self.timeframe}:latest", 3600, payload)
        except Exception:
            # best-effort logging only
            pass

    async def record_signal(self, rec: SignalRecord) -> None:
        key = f"tet:signal_history:{self.timeframe}:{rec.symbol.replace('/', '_')}"
        payload = json.dumps(asdict(rec))
        score = self._ts(rec.timestamp)
        try:
            await self.redis.zadd(key, {payload: score})
            await self.redis.expire(key, 7 * 24 * 3600)
        except Exception:
            pass

    async def bulk_record_signals(self, recs: List[SignalRecord]) -> None:
        # group by key to reduce calls
        grouped: Dict[str, Dict[str, float]] = {}
        for r in recs:
            key = f"tet:signal_history:{self.timeframe}:{r.symbol.replace('/', '_')}"
            grouped.setdefault(key, {})[json.dumps(asdict(r))] = self._ts(r.timestamp)
        try:
            for key, mapping in grouped.items():
                await self.redis.zadd(key, mapping)
                await self.redis.expire(key, 7 * 24 * 3600)
        except Exception:
            pass


class FileBackend:
    """Filesystem-based recorder backend (CSV per symbol and timeframe)."""

    def __init__(self, base_dir: str, timeframe: str):
        self.base_dir = base_dir
        self.timeframe = timeframe
        os.makedirs(self._scan_dir(), exist_ok=True)
        os.makedirs(self._signal_dir(), exist_ok=True)

    def _scan_dir(self) -> str:
        return os.path.join(self.base_dir, "scans", self.timeframe)

    def _signal_dir(self) -> str:
        return os.path.join(self.base_dir, "signals", self.timeframe)

    async def record_scan_summary(self, rec: ScanRecord) -> None:
        path = os.path.join(self._scan_dir(), "scan_history.csv")
        header = [
            "timestamp",
            "timeframe",
            "successful_count",
            "total_symbols",
            "tet_mode",
            "market_regime_stats_json",
        ]
        line = [
            rec.timestamp,
            rec.timeframe,
            str(rec.successful_count),
            str(rec.total_symbols),
            "1" if rec.tet_mode else "0",
            json.dumps(rec.market_regime_stats or {}),
        ]
        await asyncio.to_thread(self._append_csv, path, header, line)

    async def record_signal(self, rec: SignalRecord) -> None:
        filename = f"{rec.symbol.replace('/', '_')}.csv"
        path = os.path.join(self._signal_dir(), filename)
        header = [
            "timestamp",
            "symbol",
            "timeframe",
            "anchored_trend",
            "emotion_index",
            "timing_indicator",
            "signal_type",
            "signal_strength",
            "filtered",
            "market_regime",
            "current_price",
            "emotion_sign_changed",
            "trend_score",
            "joint_trend",
            "ratio_trend",
        ]
        line = [
            rec.timestamp,
            rec.symbol,
            rec.timeframe,
            _s(rec.anchored_trend),
            _s(rec.emotion_index),
            _s(rec.timing_indicator),
            rec.signal_type or "",
            _s(rec.signal_strength),
            _s(int(bool(rec.filtered)) if rec.filtered is not None else None),
            rec.market_regime or "",
            _s(rec.current_price),
            _s(int(bool(rec.emotion_sign_changed)) if rec.emotion_sign_changed is not None else None),
            _s(rec.trend_score),
            _s(rec.joint_trend),
            _s(rec.ratio_trend),
        ]
        await asyncio.to_thread(self._append_csv, path, header, line)

    async def bulk_record_signals(self, recs: List[SignalRecord]) -> None:
        for r in recs:
            await self.record_signal(r)

    def _append_csv(self, path: str, header: List[str], line: List[str]) -> None:
        is_new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as f:
            if is_new:
                f.write(",".join(header) + "\n")
            f.write(",".join(map(_sanitize_csv, line)) + "\n")


def _sanitize_csv(s: str) -> str:
    s = s if isinstance(s, str) else ("" if s is None else str(s))
    if "," in s or "\n" in s:
        return '"' + s.replace('"', '""') + '"'
    return s


def _s(v: Optional[float]) -> str:
    return "" if v is None else str(v)


class SignalRecorder:
    """Async facade for recording scan summaries and signals."""

    def __init__(
        self,
        timeframe: str,
        backend: str = "redis",
        redis_client=None,
        base_dir: Optional[str] = None,
    ) -> None:
        self.timeframe = timeframe
        if backend == "redis" and redis_client is not None:
            self._backend: AsyncRecorderBackend = RedisBackend(redis_client, timeframe)
        elif backend == "file" and base_dir is not None:
            self._backend = FileBackend(base_dir, timeframe)
        else:
            self._backend = _NullBackend()

    async def record_scan_summary(self, rec: ScanRecord) -> None:
        await self._backend.record_scan_summary(rec)

    async def record_signal(self, rec: SignalRecord) -> None:
        await self._backend.record_signal(rec)

    async def bulk_record_signals(self, recs: List[SignalRecord]) -> None:
        if not recs:
            return
        await self._backend.bulk_record_signals(recs)


class _NullBackend:
    async def record_scan_summary(self, rec: ScanRecord) -> None:
        return None

    async def record_signal(self, rec: SignalRecord) -> None:
        return None

    async def bulk_record_signals(self, recs: List[SignalRecord]) -> None:
        return None

