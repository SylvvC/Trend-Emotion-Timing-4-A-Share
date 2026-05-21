#!/usr/bin/env python3
"""
Futures Trader — stub for A-share edition.

This module originally executed Binance perpetual-futures orders.
A-shares are spot equity — leveraged perpetual-futures trading does not apply.
The class interface is preserved so that existing imports compile without errors;
all methods are no-ops that log a single warning on construction.
"""

import asyncio
import logging
from typing import Dict

logger = logging.getLogger(__name__)

_DISABLED_MSG = (
    "FuturesTrader: not applicable to A-shares (no perpetual futures). "
    "All trading calls are no-ops."
)


class DingTalkNotifier:
    """Stub notifier kept for interface compatibility."""

    def __init__(self, webhook: str = None, secret: str = None):
        self.webhook = webhook
        self.secret = secret

    def send_trading_notification(self, action: str, symbol: str, details: Dict):
        # Stub: DingTalk notifications disabled in A-share edition
        pass


class FuturesTrader:
    """
    No-op stub. Binance futures trading is not applicable to A-share spot equity.
    Preserved so existing imports compile without errors.
    """

    def __init__(self, api_key: str = "", api_secret: str = "", **kwargs):
        # Absorb all original constructor params via **kwargs — interface preserved
        self.trading_enabled = False
        self.active_positions: Dict = {}
        logger.warning(_DISABLED_MSG)

    async def initialize_exchange(self):
        # Stub: no exchange to connect to in A-share edition
        await asyncio.sleep(0)

    async def cleanup(self):
        # Stub: nothing to clean up
        await asyncio.sleep(0)

    async def handle_trading_signal(self, _symbol: str, _signal_data: Dict) -> bool:
        """Always returns False — perpetual-futures signals not applicable to A-shares."""
        logger.warning(_DISABLED_MSG)
        await asyncio.sleep(0)
        return False

    async def close_position(self, _symbol: str, reason: str = "") -> bool:
        """Always returns False — no open positions exist in A-share edition."""
        if reason:
            logger.debug("close_position called with reason=%r but trading is disabled", reason)
        await asyncio.sleep(0)
        return False
