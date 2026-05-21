"""
Unified Configuration System for TET Framework — A-Share Edition
Uses environment variables and .env files for dynamic configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Unified configuration class for the TET Framework (A-shares)"""

    # Discord Configuration
    DISCORD_APPID = os.getenv('DISCORD_APPID', '')
    DISCORD_PUBLIC_KEY = os.getenv('DISCORD_PUBLIC_KEY', '')
    DISCORD_TOKEN = os.getenv('DISCORD_TOKEN', '')
    DISCORD_WEBHOOK_URL = os.getenv('DISCORD_WEBHOOK_URL', '')
    DISCORD_IO_WEBHOOK_URL = os.getenv('DISCORD_IO_WEBHOOK_URL', '')
    DISCORD_LQ_WEBHOOK_URL = os.getenv('DISCORD_LQ_WEBHOOK_URL', '')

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

    # A-Share Symbol Lists (6-digit SSE/SZSE codes)
    DEFAULT_SYMBOLS = [
        # Blue-chip / large-cap
        "600519",  # 贵州茅台 Kweichow Moutai
        "000858",  # 五粮液 Wuliangye
        "000568",  # 泸州老窖 Luzhou Laojiao
        "600809",  # 山西汾酒 Shanxi Fenjiu
        "002594",  # 比亚迪 BYD
        "300750",  # 宁德时代 CATL
        "601318",  # 中国平安 Ping An Insurance
        "600036",  # 招商银行 China Merchants Bank
        "601166",  # 兴业银行 Industrial Bank
        "601398",  # 工商银行 ICBC
        "601288",  # 农业银行 ABC
        "601988",  # 中国银行 BOC
        "600900",  # 长江电力 Yangtze Power
        "601012",  # 隆基绿能 LONGi Green Energy
        "600438",  # 通威股份 Tongwei
        "000333",  # 美的集团 Midea Group
        "002415",  # 海康威视 Hikvision
        "600276",  # 恒瑞医药 Hengrui Pharma
        "000725",  # 京东方A BOE Technology
        "300059",  # 东方财富 East Money
        "601919",  # 中远海控 COSCO Shipping
        "600887",  # 伊利股份 Yili
        "002352",  # 顺丰控股 SF Holdings
        "601857",  # 中国石油 PetroChina
        "600028",  # 中国石化 Sinopec
        "601628",  # 中国人寿 China Life Insurance
        "300124",  # 汇川技术 Inovance Technology
        "600600",  # 青岛啤酒 Tsingtao Brewery
        "601899",  # 紫金矿业 Zijin Mining
        "000001",  # 平安银行 Ping An Bank
    ]

    # Market Index Symbols (used as benchmarks in TET analysis)
    # Format: AKShare prefix "sh" (SSE) or "sz" (SZSE) + 6-digit code
    INDEX_SYMBOLS = [
        "sh000001",  # 上证指数 SSE Composite
        "sh000300",  # 沪深300 CSI 300
        "sh000905",  # 中证500 CSI 500
        "sz399006",  # 创业板指 ChiNext
        "sz399001",  # 深证成指 SZSE Component
    ]

    # Default benchmark for TET joint Trend-Score analysis
    DEFAULT_BENCHMARK = os.getenv('DEFAULT_BENCHMARK', 'sh000300')  # CSI 300

    # Monitoring Parameters
    # Timeframe options: 'daily', '60' (60-min), '30', '15', '5', '1'
    TIMEFRAME = os.getenv('TIMEFRAME', 'daily')
    LOOKBACK_DAYS = int(os.getenv('LOOKBACK_DAYS', '365'))
    SCAN_INTERVAL = int(os.getenv('SCAN_INTERVAL', '300'))  # seconds between scans

    # Signal Thresholds (Timing-Indicator range is [-2.0, 2.0], threshold ±1.0 per paper)
    STRONG_BUY_THRESHOLD = float(os.getenv('STRONG_BUY_THRESHOLD', '1.0'))
    STRONG_SELL_THRESHOLD = float(os.getenv('STRONG_SELL_THRESHOLD', '-1.0'))
    HIGH_CONFIDENCE_THRESHOLD = int(os.getenv('HIGH_CONFIDENCE_THRESHOLD', '75'))

    # Entry & Filtering Parameters
    ENTRY_MIN_TIMING = float(os.getenv('ENTRY_MIN_TIMING', '1.0'))
    ENTRY_MIN_TIMING_TEST = float(os.getenv('ENTRY_MIN_TIMING_TEST', '0.8'))
    COOLDOWN_BARS = int(os.getenv('COOLDOWN_BARS', '4'))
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

# Module-level convenience aliases
appid = config.DISCORD_APPID
publickey = config.DISCORD_PUBLIC_KEY
token = config.DISCORD_TOKEN
url = f"https://discord.com/api/oauth2/authorize?client_id={config.DISCORD_APPID}&permissions=8&scope=bot"
webhook_url = config.DISCORD_WEBHOOK_URL
io_webhook_url = config.DISCORD_IO_WEBHOOK_URL
lq_webhook_url = config.DISCORD_LQ_WEBHOOK_URL

ticker_db = config.ticker_db
liq_db = config.liq_db
ob_db = config.ob_db
oi_db = config.oi_db
signal_db = config.signal_db

DEFAULT_SYMBOLS = config.DEFAULT_SYMBOLS
INDEX_SYMBOLS = config.INDEX_SYMBOLS
DEFAULT_BENCHMARK = config.DEFAULT_BENCHMARK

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
