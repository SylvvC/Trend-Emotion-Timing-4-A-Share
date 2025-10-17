"""
Unified Configuration System for TET Framework
Uses environment variables and .env files for dynamic configuration
"""

import os
from dotenv import load_dotenv
from typing import List, Dict, Any

# Load .env file if it exists
load_dotenv()

class Config:
    """Unified configuration class for the TET Framework"""

    # Binance API Configuration
    BN_API_KEY = os.getenv('BN_API_KEY', 'NSKvDYxR6SP4YDHi4ltFsSKY1sYq0L0SdTtY2lyKAnaVRoPe2fSs8uqcDeDpc60p')
    BN_API_SECRET = os.getenv('BN_API_SECRET', 'DfG51bUCPAOXM1c6stXGvoLr38cvEmgpmyZfPMbTL7TaVqSWFnB9ozyZURDXYA4x')
    BN_LISTEN_KEY = os.getenv('BN_LISTEN_KEY', 'oWuKMlK1QxDhMMbS87HaezTaBU9nJQwAYpuF1PH8cocbOZ3I0rm5MsKaqWHpO9rt')

    # Proxy Configuration
    HTTP_PROXY = os.getenv('HTTP_PROXY', 'http://localhost:7890')
    HTTPS_PROXY = os.getenv('HTTPS_PROXY', 'http://localhost:7890')

    # Discord Configuration
    DISCORD_APPID = os.getenv('DISCORD_APPID', '1148928518948929566')
    DISCORD_PUBLIC_KEY = os.getenv('DISCORD_PUBLIC_KEY', 'c07cb7ba0498cb3aabe048db2f2c3d8c25a89a1c1a74d3baf1bb7be1d34c87d8')
    DISCORD_TOKEN = os.getenv('DISCORD_TOKEN', 'MTE0ODgwMDk5NDQwMzE2MDE0NA.GWoXf8.yWb7X9lh61BB0Y5ATp-r4ArUL3m32QsnEYAn7g')
    DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL', 'https://discord.com/api/webhooks/1150697175609786418/0ra8yty3RU2HD5HN33HBZShO8MIL_KNFh2zn7VPPX4eUWo3AVgipq8j6yFCnXMwUpGG0')
    DISCORD_IO_WEBHOOK_URL = os.getenv('DISCORD_IO_WEBHOOK_URL', 'https://discordapp.com/api/webhooks/1150812458055901316/Kip1NXBUvkx932gBba2U5g4UMgixRCVNHzkRYiLGTiTHnIy94V2Q99UIVBXEuWEngIv-')
    DISCORD_LQ_WEBHOOK_URL = os.getenv('DISCORD_LQ_WEBHOOK_URL', 'https://discord.com/api/webhooks/1150697175609786418/0ra8yty3RU2HD5HN33HBZShO8MIL_KNFh2zn7VPPX4eUWo3AVgipq8j6yFCnXMwUpGG0')

    # WebSocket URLs
    LIQUIDATION_URL = os.getenv('LIQUIDATION_URL', 'wss://fstream.binance.com/ws/!forceOrder@arr')
    TICKER_URL = os.getenv('TICKER_URL', 'wss://stream.binance.com:9443/ws/!ticker@arr')
    DEPTH_URL = os.getenv('DEPTH_URL', 'wss://stream.binance.com:9443/ws/{symbol}@depth@1000ms')
    DEPTH_SNAPSHOT_URL = os.getenv('DEPTH_SNAPSHOT_URL', 'https://api.binance.com/api/v3/depth?symbol={symbol}&limit={limit}')

    # Redis Configuration
    @property
    def redis_host(self) -> str:
        return os.getenv('REDIS_HOST', 'localhost')

    @property
    def redis_port(self) -> int:
        return int(os.getenv('REDIS_PORT', '6388'))

    @property
    def redis_password(self) -> str:
        return os.getenv('REDIS_PASSWORD', '')

    @property
    def ticker_db(self) -> str:
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        db_num = os.getenv('TICKER_DB', '4')
        return f'redis://{password_part}{self.redis_host}:{self.redis_port}/{db_num}'

    @property
    def liq_db(self) -> str:
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        db_num = os.getenv('LIQ_DB', '1')
        return f'redis://{password_part}{self.redis_host}:{self.redis_port}/{db_num}'

    @property
    def ob_db(self) -> str:
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        db_num = os.getenv('OB_DB', '3')
        return f'redis://{password_part}{self.redis_host}:{self.redis_port}/{db_num}'

    @property
    def oi_db(self) -> str:
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        db_num = os.getenv('OI_DB', '0')
        return f'redis://{password_part}{self.redis_host}:{self.redis_port}/{db_num}'

    @property
    def signal_db(self) -> str:
        password_part = f":{self.redis_password}@" if self.redis_password else ""
        db_num = os.getenv('SIGNAL_DB', '2')
        return f'redis://{password_part}{self.redis_host}:{self.redis_port}/{db_num}'

    # Symbol Lists
    DEFAULT_SYMBOLS = [
        "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT",
        "ADA/USDT", "SOL/USDT", "DOGE/USDT", "DOT/USDT",
        "UNI/USDT", "LINK/USDT", "AVAX/USDT", "MEME/USDT",
        "PUMP/USDT", "PEOPLE/USDT", "BOME/USDT", "ARB/USDT",
        "FTM/USDT", "AXS/USDT", "SAND/USDT", "ENA/USDT",
        "NEAR/USDT", "ALGO/USDT", "XLM/USDT", "AAVE/USDT",
        "XPL/USDT", "FIL/USDT", "ARB/USDT", "ETHFI/USDT",
        "LINEA/USDT", "IP/USDT", "FARTCOIN/USDT",
        "LIT/USDT", "MKR/USDT",
        "SUSHI/USDT", "CRV/USDT", "1000BONK/USDT",
        "1000SHIB/USDT", "1000PEPE/USDT", "AVAX/USDT",
        "PENGU/USDT", "AAVE/USDT","HYPER/USDT",
        "SUI/USDT", "TRX/USDT", "TRUMP/USDT", "PUMP/USDT", "WIF/USDT",
        "HBAR/USDT", "APT/USDT", "SEI/USDT", "LDO/USDT", "TAO/USDT",
        "TON/USDT", "TIA/USDT", "INJ/USDT", "HBAR/USDT",
        "ONDO/USDT", "FET/USDT", "NMR/USDT", "ETC/USDT", "BCH/USDT"
    ]

    # DeFi Symbols
    DEFI_SYMBOLS = [
        'UNI/USDT', 'AAVE/USDT', 'COMP/USDT', 'MKR/USDT', 'YFI/USDT',
        'SUSHI/USDT', 'CRV/USDT', '1INCH/USDT', 'BAL/USDT', 'SNX/USDT'
    ]

    # Layer1 Symbols
    LAYER1_SYMBOLS = [
        'ETH/USDT', 'BNB/USDT', 'ADA/USDT', 'SOL/USDT', 'DOT/USDT',
        'AVAX/USDT', 'NEAR/USDT', 'ATOM/USDT', 'FTM/USDT', 'LUNA/USDT'
    ]

    # Monitoring Parameters
    TIMEFRAME = os.getenv('TIMEFRAME', '15m')
    LOOKBACK_DAYS = int(os.getenv('LOOKBACK_DAYS', '30'))
    SCAN_INTERVAL = int(os.getenv('SCAN_INTERVAL', '30'))

    # Signal Thresholds
    STRONG_BUY_THRESHOLD = float(os.getenv('STRONG_BUY_THRESHOLD', '1.0'))
    STRONG_SELL_THRESHOLD = float(os.getenv('STRONG_SELL_THRESHOLD', '-1.0'))
    HIGH_CONFIDENCE_THRESHOLD = int(os.getenv('HIGH_CONFIDENCE_THRESHOLD', '75'))

    # Entry & Filtering Parameters (moved from services)
    ENTRY_MIN_TIMING = float(os.getenv('ENTRY_MIN_TIMING', '1.0'))
    ENTRY_MIN_TIMING_TEST = float(os.getenv('ENTRY_MIN_TIMING_TEST', '0.8'))
    COOLDOWN_BARS = int(os.getenv('COOLDOWN_BARS', '4'))
    # Confirm timeframe thresholds (kept for completeness)
    CONFIRM_TF_TREND_THRESH_LONG = float(os.getenv('CONFIRM_TF_TREND_THRESH_LONG', '0.4'))
    CONFIRM_TF_TREND_THRESH_SHORT = float(os.getenv('CONFIRM_TF_TREND_THRESH_SHORT', '-0.4'))

    # Notification Settings
    ENABLE_NOTIFICATIONS = os.getenv('ENABLE_NOTIFICATIONS', 'true').lower() == 'true'
    NOTIFICATION_TYPES = os.getenv('NOTIFICATION_TYPES', 'STRONG_BUY,STRONG_SELL').split(',')

    # Data Storage
    SIGNAL_HISTORY_FILE = os.getenv('SIGNAL_HISTORY_FILE', 'signal_history.json')
    LOG_FILE = os.getenv('LOG_FILE', 'tet_signals.log')
    MAX_HISTORY_RECORDS = int(os.getenv('MAX_HISTORY_RECORDS', '1000'))


# Create global config instance
config = Config()

# Backward compatibility - expose common variables at module level
HTTP_PROXY = config.HTTP_PROXY
HTTPS_PROXY = config.HTTPS_PROXY
BN_API_KEY = config.BN_API_KEY
BN_API_SECRET = config.BN_API_SECRET
BN_LISTEN_KEY = config.BN_LISTEN_KEY
appid = config.DISCORD_APPID
publickey = config.DISCORD_PUBLIC_KEY
token = config.DISCORD_TOKEN
url = f"https://discord.com/api/oauth2/authorize?client_id={config.DISCORD_APPID}&permissions=8&scope=bot"
webhook_url = config.DISCORD_WEBHOOK_URL
io_webhook_url = config.DISCORD_IO_WEBHOOK_URL
lq_webhook_url = config.DISCORD_LQ_WEBHOOK_URL
liquidation_url = config.LIQUIDATION_URL
ticker_url = config.TICKER_URL
depth_url = config.DEPTH_URL
depth_snapshot_url = config.DEPTH_SNAPSHOT_URL
ticker_db = config.ticker_db
liq_db = config.liq_db
ob_db = config.ob_db
oi_db = config.oi_db
signal_db = config.signal_db
DEFAULT_SYMBOLS = config.DEFAULT_SYMBOLS
DEFI_SYMBOLS = config.DEFI_SYMBOLS
LAYER1_SYMBOLS = config.LAYER1_SYMBOLS
TIMEFRAME = config.TIMEFRAME
LOOKBACK_DAYS = config.LOOKBACK_DAYS
SCAN_INTERVAL = config.SCAN_INTERVAL
STRONG_BUY_THRESHOLD = config.STRONG_BUY_THRESHOLD
STRONG_SELL_THRESHOLD = config.STRONG_SELL_THRESHOLD
HIGH_CONFIDENCE_THRESHOLD = config.HIGH_CONFIDENCE_THRESHOLD
ENABLE_NOTIFICATIONS = config.ENABLE_NOTIFICATIONS
NOTIFICATION_TYPES = config.NOTIFICATION_TYPES
SIGNAL_HISTORY_FILE = config.SIGNAL_HISTORY_FILE
LOG_FILE = config.LOG_FILE
MAX_HISTORY_RECORDS = config.MAX_HISTORY_RECORDS
ENTRY_MIN_TIMING = config.ENTRY_MIN_TIMING
ENTRY_MIN_TIMING_TEST = config.ENTRY_MIN_TIMING_TEST
COOLDOWN_BARS = config.COOLDOWN_BARS
CONFIRM_TF_TREND_THRESH_LONG = config.CONFIRM_TF_TREND_THRESH_LONG
CONFIRM_TF_TREND_THRESH_SHORT = config.CONFIRM_TF_TREND_THRESH_SHORT
