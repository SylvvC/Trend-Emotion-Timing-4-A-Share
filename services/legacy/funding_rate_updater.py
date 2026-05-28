"""
Funding rate updater — stub for A-share edition.

Funding rates are a perpetual-futures concept (Binance, Bybit, etc.).
A-shares are spot equity — there are no funding rates.
This module is kept as a no-op so that any import does not crash.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class FundingRateUpdater:
    """No-op stub. Funding rates do not exist for A-share equities."""

    async def run_continuous(self):
        logger.warning(
            "FundingRateUpdater: not applicable to A-shares (no perpetual futures). "
            "This service is disabled."
        )
        await asyncio.sleep(0)


async def main():
    logger.warning("funding_rate_updater: disabled for A-share edition.")
    await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
