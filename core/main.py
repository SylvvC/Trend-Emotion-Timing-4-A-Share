import os
import aiohttp
import asyncio
import logging
import ccxt.async_support as ccxt
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import redis.asyncio as redis

from config import *
from tet_analyzer import main as tet_main

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

os.environ["http_proxy"] = HTTP_PROXY
os.environ["https_proxy"] = HTTPS_PROXY

# Global debug flag
DEBUG_MODE = os.getenv('DEBUG', 'False').lower() in ('true', '1', 't')

# Batch size for processing symbols to avoid exceeding CCXT limits
BATCH_SIZE = 50
# Delay between batches to ensure rate limiting
BATCH_DELAY = 5

async def create_exchange():
    session = aiohttp.ClientSession(
        connector=aiohttp.TCPConnector(
            ssl=False,
            limit=100,
            limit_per_host=30,
            ttl_dns_cache=300,
            use_dns_cache=True,
            keepalive_timeout=30
        ),
        timeout=aiohttp.ClientTimeout(
            total=30,
            connect=10,
            sock_read=20,
            sock_connect=10
        )
    )
    
    exchange = ccxt.binance({
        'apiKey': BN_API_KEY,
        'secret': BN_API_SECRET,
        'aiohttp_proxy': HTTP_PROXY,
        'aiohttpClient': session,
        'rateLimit': 1200,
        'enableRateLimit': True,
        'options': {
            'defaultType': 'future',
            'adjustForTimeDifference': True
        },
        'timeout': 30000,
    })
    
    return session, exchange