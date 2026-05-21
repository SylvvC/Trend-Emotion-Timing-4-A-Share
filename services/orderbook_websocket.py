"""
Order Book WebSocket — stub for A-share edition.

This service originally streamed L2 order-book data from Binance.
A-share real-time L2 depth data is not available through AKShare's public API.
The class interface is preserved so imports do not crash.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class OrderBookWebSocket:
    """No-op stub. Real-time L2 order-book streaming not available for A-shares."""

    async def run_orderbook_websocket(self):
        # Stub: Binance order-book WebSocket disabled in A-share edition
        logger.warning(
            "OrderBookWebSocket: not applicable to A-shares. "
            "This service is disabled."
        )
        await asyncio.sleep(0)


async def main():
    logger.warning("orderbook_websocket: disabled for A-share edition.")
    await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
