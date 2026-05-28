"""
Unified Configuration System for TET Framework — A-Share Edition
Uses environment variables and .env files for dynamic configuration
"""

import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Unified configuration class for the TET Framework (A-shares)"""

    # Notification Configuration (Telegram / DingTalk)
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '')
    DINGTALK_WEBHOOK = os.getenv('DINGTALK_WEBHOOK', '')
    DINGTALK_SECRET = os.getenv('DINGTALK_SECRET', '')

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

    # A-Share Symbol Lists — New Energy & Electrical Equipment Focus
    DEFAULT_SYMBOLS = [
        # ── 储能 / 动力电池 ──────────────────────────────────────────────────
        "300750",  # 宁德时代 CATL          全球第一动力/储能电池
        "002594",  # 比亚迪 BYD             整车+刀片电池
        "300014",  # 亿纬锂能 EVE Energy    消费+动力+储能电池
        "002812",  # 恩捷股份 Enjie         隔膜龙头
        "002460",  # 赣锋锂业 Ganfeng       锂资源+电池
        "002466",  # 天齐锂业 Tianqi        锂矿龙头
        "002074",  # 国轩高科 Guoxuan       磷酸铁锂电池
        "603659",  # 璞泰来 Putailai        负极材料+隔膜
        # ── 光伏 / 逆变器 ────────────────────────────────────────────────────
        "300274",  # 阳光电源 Sungrow       光伏逆变器全球第一
        "601012",  # 隆基绿能 LONGi         单晶硅片/组件
        "600438",  # 通威股份 Tongwei       硅料+电池片
        "002129",  # TCL中环 Zhonghuan      硅片+薄膜
        "605117",  # 德业股份 Deye          微逆/储能逆变器
        "688390",  # 固德威 Goodwe          组串逆变器（科创板）
        # ── 风电 ─────────────────────────────────────────────────────────────
        "002202",  # 金风科技 Goldwind      风电整机龙头
        "601615",  # 明阳智能 MingYang      海上风电整机
        # ── 清洁能源运营 ──────────────────────────────────────────────────────
        "600900",  # 长江电力 Yangtze Power 水电装机最大
        "600905",  # 三峡能源 CTG           风光储一体化
        "600025",  # 华能水电 Huaneng Hydro 云南水电
        # ── 输配电 / 电力设备 ────────────────────────────────────────────────
        "600089",  # 特变电工 TBEA          变压器+硅料
        "600875",  # 东方电气 Dongfang      发电设备+氢能
        "601727",  # 上海电气 SEHK          电力装备
        "601877",  # 正泰电器 CHINT         低压电器龙头
        # ── 智能电网 ─────────────────────────────────────────────────────────
        "600406",  # 国电南瑞 NARI          电网自动化龙头
        "601669",  # 中国电建 POWERCHINA    电力工程+新能源
        "000400",  # 许继电气 XJ Electric   继电保护+电网
        # ── 工控 / 电力电子 ──────────────────────────────────────────────────
        "300124",  # 汇川技术 Inovance      工业驱动+新能源部件
        "300037",  # 新宙邦 Capchem         电解液
        "300919",  # 中伟股份 CNGR          三元前驱体
        "300990",  # 盛弘股份 Shengong      储能PCS / 充电桩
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
    LOOKBACK_DAYS = int(os.getenv('LOOKBACK_DAYS', '900'))  # daily needs 512+ candles ≈ 900 calendar days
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
telegram_bot_token = config.TELEGRAM_BOT_TOKEN
telegram_chat_id = config.TELEGRAM_CHAT_ID
dingtalk_webhook = config.DINGTALK_WEBHOOK
dingtalk_secret = config.DINGTALK_SECRET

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
