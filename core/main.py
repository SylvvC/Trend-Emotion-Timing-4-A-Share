import os
import asyncio
import logging
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import redis.asyncio as redis

from config import DEFAULT_SYMBOLS, TIMEFRAME, LOOKBACK_DAYS, SCAN_INTERVAL, signal_db
from tet_analyzer import main as tet_main

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Global debug flag
DEBUG_MODE = os.getenv('DEBUG', 'False').lower() in ('true', '1', 't')

# Batch size for scanning A-share symbols
BATCH_SIZE = 50
BATCH_DELAY = 5