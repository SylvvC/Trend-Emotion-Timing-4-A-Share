"""
Liquidation WebSocket — stub for A-share edition.

Liquidation events come from perpetual-futures exchanges (Binance, Bybit).
A-shares are spot equity — forced liquidation in this sense does not exist.
This module is kept as a no-op so that any import does not crash.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class LiquidationWebSocket:
    """No-op stub. Liquidation events do not exist for A-share spot equities."""

    async def run_liquidation_websocket(self):
        logger.warning(
            "LiquidationWebSocket: not applicable to A-shares (no perpetual futures). "
            "This service is disabled."
        )
        await asyncio.sleep(0)


async def main():
    logger.warning("liquidation_websocket: disabled for A-share edition.")
    await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
