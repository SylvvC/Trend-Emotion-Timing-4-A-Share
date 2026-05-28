"""
Open Interest data updater — stub for A-share edition.

Open Interest is a derivatives concept (perpetual futures, options).
A-shares are spot equity — exchange-level OI in the crypto sense does not apply.
This module is kept as a no-op so that any import does not crash.
"""

import asyncio
import logging

logger = logging.getLogger(__name__)


class OIDataUpdater:
    """No-op stub. Perpetual-futures OI does not exist for A-share equities."""

    async def run_continuous(self):
        logger.warning(
            "OIDataUpdater: not applicable to A-shares (no perpetual futures). "
            "This service is disabled."
        )
        await asyncio.sleep(0)


async def main():
    logger.warning("oi_data_updater: disabled for A-share edition.")
    await asyncio.sleep(0)


if __name__ == "__main__":
    asyncio.run(main())
