"""
TET Framework Fast Scanner - 基于Trend-Emotion-Timing理论的智能交易扫描器

核心特性:
- TET三重验证: Anchored-Trend > 0.5 AND Emotion < -0.5 AND Trend-Score > 0.3
- 市场Regime识别: Bull/Bear/Ranging/Transition状态分类
- 动态多时间框架验证: 主信号 + 确认级别 + 背景级别（自动层级选择）
- 反向信号平仓: 情绪转overbought/锚定趋势转负时自动平仓
- 智能仓位管理: 基于TET指标强度动态调整仓位(0.5-2.0倍)

解决痛点:
- 避免熊市抄底陷阱: Bear状态下自动停止买入
- 动态大周期过滤: 根据主时间框架自动选择过滤级别
- 情绪时机把握: 在情绪符号变化时优先开仓
"""

import asyncio
import json
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import sys
import os
import time
from asyncio import Semaphore
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
# 在现有的import部分后添加
import requests
import hmac
import hashlib
import base64
import urllib.parse

# Add project root and core to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'core'))

from core.data_processor import CryptoDataProcessor
from core.technical_indicators import TechnicalIndicators  # 直接使用原始组件
from core.anchoring_mechanism import AnchoringMechanism   # 直接使用原始组件
from core.futures_trader import FuturesTrader  # 添加合约交易器

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)



# 添加通知类（从real_time_signals.py复制）
class DingTalk:
    def __init__(self, webhook: str, secret: str = None):
        self.webhook = webhook
        self.secret = secret
        self._last_alert_ts = {}  # 按交易对分别记录上次告警时间戳

    def gen_dingtalk_signed_url(self, base_url, access_token, secret):
        timestamp = str(round(time.time() * 1000))
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        signed_url = f"{base_url}?access_token={access_token}&timestamp={timestamp}&sign={sign}"
        return signed_url

    def send(self, title: str, text_lines: List[str], cooldown: int = 60, symbol: str = None):
        if not self.webhook:
            return

        # 使用symbol作为key，如果没有symbol就用全局key
        key = symbol if symbol else 'global'
        now = time.time()

        if key in self._last_alert_ts and now - self._last_alert_ts[key] < cooldown:
            return

        self._last_alert_ts[key] = now
        
        content = "\n".join(text_lines)
        payload = {
            "msgtype": "markdown",
            "markdown": {"title": title, "text": content}
        }
        
        try:
            if self.secret:
                if "access_token=" in self.webhook:
                    access_token = self.webhook.split("access_token=")[1].split("&")[0]
                    base_url = self.webhook.split("?")[0]
                    signed_url = self.gen_dingtalk_signed_url(base_url, access_token, self.secret)
                    resp = requests.post(signed_url, json=payload, timeout=3)
                else:
                    logger.error("[DingTalk] Invalid webhook format for signing")
                    return
            else:
                resp = requests.post(self.webhook, json=payload, timeout=3)
            
            if resp.status_code >= 300:
                logger.error(f"[DingTalk] HTTP {resp.status_code}: {resp.text}")
            else:
                response_data = resp.json()
                if response_data.get("errcode") != 0:
                    logger.error(f"[DingTalk] API Error: {response_data}")
                else:
                    safe_title = title.encode('ascii', errors='ignore').decode('ascii')
                    logger.info(f"[DingTalk] Alert sent: {safe_title}")
                    
        except Exception as e:
            logger.error(f"[DingTalk] error: {e}")

class Telegram:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self._last_alert_ts = {}  # 按交易对分别记录上次告警时间戳
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    def send(self, title: str, text_lines: List[str], cooldown: int = 60, symbol: str = None):
        if not self.bot_token or not self.chat_id:
            logger.warning("[Telegram] Bot token or chat ID not configured")
            return

        # 使用symbol作为key，如果没有symbol就用全局key
        key = symbol if symbol else 'global'
        now = time.time()

        if key in self._last_alert_ts and now - self._last_alert_ts[key] < cooldown:
            logger.info(f"[Telegram] Cooldown active for {key}, skipping message. Last sent: {now - self._last_alert_ts[key]:.1f}s ago")
            return

        self._last_alert_ts[key] = now
        
        logger.info(f"[Telegram] Sending message to chat {self.chat_id}")
        
        content = "\n".join(text_lines)
        
        # 清理可能导致解析错误的字符
        content = content.replace("**", "").replace("*", "")
        content = content.replace("## ", "")
        content = content.replace("---", "──────────")
        content = content.replace("`", "")
        content = content.replace("_", " ")
        content = content.replace("[", "(").replace("]", ")")
        
        title_clean = title.replace("**", "").replace("*", "")
        title_clean = title_clean.replace("`", "").replace("_", " ")
        
        final_message = f"{title_clean}\n\n{content}"
        
        if len(final_message) > 4096:
            final_message = final_message[:4090] + "..."
            logger.warning(f"[Telegram] Message truncated due to length limit")
        
        payload = {
            "chat_id": self.chat_id,
            "text": final_message,
            "disable_web_page_preview": True
        }
        
        try:
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            retry_strategy = Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["POST"]
            )
            
            session = requests.Session()
            adapter = HTTPAdapter(max_retries=retry_strategy)
            session.mount("https://", adapter)
            
            configs = [
                {"verify": True, "timeout": 15},
                {"verify": False, "timeout": 15},
                {"verify": True, "timeout": 30},
            ]
            
            resp = None
            last_error = None
            
            for config in configs:
                try:
                    resp = session.post(self.api_url, json=payload, **config)
                    break
                except Exception as e:
                    last_error = e
                    continue
            
            if resp is None:
                raise last_error or Exception("All connection attempts failed")
            
            if resp.status_code >= 300:
                logger.error(f"[Telegram] HTTP {resp.status_code}: {resp.text}")
                if resp.status_code == 400:
                    logger.debug(f"[Telegram] Failed payload: {payload}")
            else:
                response_data = resp.json()
                if not response_data.get("ok"):
                    logger.error(f"[Telegram] API Error: {response_data}")
                    logger.debug(f"[Telegram] Failed payload: {payload}")
                else:
                    safe_title = title.encode('ascii', errors='ignore').decode('ascii')
                    logger.info(f"[Telegram] Alert sent: {safe_title}")
                    
        except Exception as e:
            logger.error(f"[Telegram] error: {e}")
            safe_title = title.encode('ascii', errors='ignore').decode('ascii')
            logger.warning(f"[Telegram] Failed to send alert, logged locally: {safe_title}")
            
            if "SSL" in str(e) or "ssl" in str(e).lower():
                logger.info("[Telegram] SSL错误可能需要代理或网络配置调整")

class FastScanner:
    """快速扫描服务 - 完全复现real_time_signals.py的原始逻辑"""
    
    def __init__(self, dingtalk_webhook: str = None, dingtalk_secret: str = None,
         telegram_bot_token: str = None, telegram_chat_id: str = None,
         enable_trading: bool = False, api_key: str = None, api_secret: str = None,
         test_trading: bool = False, max_positions: int = None,
         stop_loss_pct: float = None, take_profit_pct: float = None,
         timeframe: str = "15m", enable_martingale: bool = False,
         martingale_max_levels: int = 3, martingale_multiplier: float = 2.0, enable_enhanced_indicators: bool = False):

        # 添加通知配置
        self.dingtalk = None
        if dingtalk_webhook:
            self.dingtalk = DingTalk(dingtalk_webhook, dingtalk_secret)
            logger.info("DingTalk alerts enabled")
        
        self.telegram = None
        if telegram_bot_token and telegram_chat_id:
            self.telegram = Telegram(telegram_bot_token, telegram_chat_id)
            logger.info("Telegram alerts enabled")
        
        # 报警阈值 - 与real_time_signals.py一致
        self.alert_timing_threshold = 1.5     # timing指标阈值
        self.alert_confidence_threshold = 75  # 置信度阈值
        
        # 历史信号缓存，用于检测新信号
        self.last_signals = {}

        # 多时间框架信号缓存
        self.timeframe_signals = {}

        # 连续信号计数器
        self.consecutive_signal_count = {}

        # TET理论增强：情绪符号变化历史
        self.emotion_history = {}  # {symbol: [emotion_values]}
        self.emotion_history_length = 10  # 保留最近10个值

        # 市场状态缓存
        self.market_regime_cache = {}
        self.regime_cache_ttl = 900  # 15分钟缓存

        # 当前市场情绪转折率（用于TET稳定性检查）
        self.current_emotion_change_rate = 0.0

        # TET模式开关
        self.use_tet_logic = True  # 默认使用TET理论逻辑

        # 时间框架配置 - 动态层级
        self.timeframe = timeframe
        self.confirm_timeframe = self._get_confirm_timeframe(timeframe)
        self.background_timeframe = self._get_background_timeframe(timeframe)

        # 基准配置
        self.benchmark_symbol = "BTC/USDT"

        # 合约交易功能
        self.enable_trading = enable_trading
        self.test_trading = test_trading
        self.test_trade_executed = False  # 测试交易执行标志
        self.futures_trader = None

        # 交易风控参数 (如果未提供则使用默认值)
        self.max_positions = max_positions if max_positions is not None else 10
        self.stop_loss_pct = stop_loss_pct if stop_loss_pct is not None else 0.03  # 3%
        self.take_profit_pct = take_profit_pct if take_profit_pct is not None else 0.08  # 8%

        if (enable_trading or test_trading) and api_key and api_secret:
            self.futures_trader = FuturesTrader(
                api_key=api_key,
                api_secret=api_secret,
                leverage=20,  # 20倍杠杆
                position_size_usdt=100.0,  # 100U总仓位
                testnet=False,  # 实盘交易
                dingtalk_webhook=dingtalk_webhook,  # 钉钉通知开仓
                dingtalk_secret=dingtalk_secret,
                max_positions=self.max_positions,  # 传递最大持仓数
                stop_loss_pct=self.stop_loss_pct,  # 传递止损百分比
                take_profit_pct=self.take_profit_pct,  # 传递止盈百分比
                enable_martingale=enable_martingale,  # 马丁格尔开关
                martingale_max_levels=martingale_max_levels,  # 马丁最大层数
                martingale_multiplier=martingale_multiplier  # 马丁递增倍率
            )
            if test_trading:
                logger.info("🧪 测试交易模式已启用 - 将执行一次测试开仓")
            else:
                logger.info(f"✅ 合约交易功能已启用 - 20x杠杆，100U仓位")
                logger.info(f"   风控设置: 最大{self.max_positions}个持仓, 止损{self.stop_loss_pct*100:.1f}%, 止盈{self.take_profit_pct*100:.1f}%")
        else:
            logger.info("ℹ️ 合约交易功能未启用")

        self.data_processor = CryptoDataProcessor()
        # Recorder for historical signal/scan storage (initialized in __aenter__)
        self.recorder = None
        
        # 使用与real_time_signals.py完全相同的组件
        self.ti = TechnicalIndicators(enable_enhanced_indicators=enable_enhanced_indicators)
        if getattr(self.ti, 'enable_enhanced_indicators', False):
            logger.info("✅ 增强指标已开启：将加载 OI/清算/盘口 增强数据并启用增强计算链路")
        else:
            logger.info("ℹ️ 增强指标未开启：使用标准指标计算链路")
        self.am = AnchoringMechanism()
        
        self.scan_interval = 5
        self.is_running = False
        
        # 并发优化参数
        self.batch_size = 8
        self.max_concurrent_batches = 25
        self.semaphore = Semaphore(self.max_concurrent_batches)
        
        # 线程池用于CPU密集型计算
        self.thread_pool = ThreadPoolExecutor(max_workers=16)
        
        # 缓存预加载控制
        self.preload_cache = {}
        self.cache_ttl = 300
        
        # 信号阈值 - 根据TET框架优化
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0

        # TET理论核心参数（考虑多空不对称性）
        self.tet_long_trend_threshold = 0.5     # 多头锚定趋势阈值
        self.tet_short_trend_threshold = 0.4    # 空头锚定趋势阈值（空头市场更猛烈）
        self.tet_oversold_threshold = 0.5       # 超卖阈值（emotion < -threshold时买入）
        self.tet_overbought_threshold = 0.5     # 超买阈值（emotion > threshold时卖出）
        self.consecutive_signals_required = 2   # 连续信号要求（保留）

        # 与回测一致的进场过滤参数（新增 gating，不改变原有BUY/SELL阈值定义）
        self.trend_threshold = self.tet_long_trend_threshold  # 统一趋势阈值（多头使用既有设置）
        self.emotion_neutral_threshold = 0.2  # 低情绪阈值（|emotion| < 0.2）
        self.cooldown_bars = 4                # 每个方向的冷却K线数

        # 每个方向的上次进场K线索引（避免过度交易）
        self.last_long_entry_bar_index: Dict[str, int] = {}
        self.last_short_entry_bar_index: Dict[str, int] = {}

        # TET理论增强风控
        self.regime_history = {}  # 市场状态历史
        self.total_positions_opened = 0  # 总开仓次数
        self.successful_positions = 0  # 成功开仓次数
        
        # 从配置文件导入交易对列表
        try:
            from core.config import DEFAULT_SYMBOLS
            self.symbols = DEFAULT_SYMBOLS
            logger.info(f"已从配置文件加载 {len(self.symbols)} 个交易对")
        except ImportError:
            self.symbols = [
                "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT",
                "SOL/USDT", "DOGE/USDT", "DOT/USDT", "UNI/USDT", "LINK/USDT",
                "AVAX/USDT", "MEME/USDT", "PUMP/USDT", "PEOPLE/USDT", "BOME/USDT",
                "ARB/USDT", "MATIC/USDT", "FTM/USDT", "SAND/USDT", "AXS/USDT",
                "NEAR/USDT", "ALGO/USDT", "XLM/USDT", "LIT/USDT", "MKR/USDT"
            ]
            logger.warning("配置文件导入失败，使用默认交易对列表")
        
    async def __aenter__(self):
        await self.data_processor.initialize()
        # 初始化合约交易器
        if self.futures_trader:
            await self.futures_trader.initialize_exchange()
        # Initialize SignalRecorder with Redis backend (minimal intrusion)
        try:
            from core.signal_recorder import SignalRecorder
            if getattr(self.data_processor, 'redis_client', None):
                self.recorder = SignalRecorder(
                    timeframe=self.timeframe,
                    backend="redis",
                    redis_client=self.data_processor.redis_client,
                )
        except Exception:
            self.recorder = None
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.data_processor.cleanup()
        if self.futures_trader:
            await self.futures_trader.cleanup()
        if self.thread_pool:
            self.thread_pool.shutdown(wait=True)
    
    def _get_kline_redis_key(self, symbol: str, timeframe: str = None) -> str:
        """获取K线数据Redis键名，包含时间框架"""
        tf = timeframe or self.timeframe
        return f"tet:kline:{tf}:{symbol.replace('/', '_')}"

    def _get_signal_redis_key(self, symbol: str, timeframe: str = None) -> str:
        """获取信号数据Redis键名，包含时间框架"""
        tf = timeframe or self.timeframe
        return f"tet:signal:{tf}:{symbol.replace('/', '_')}"

    def _get_emotion_history_redis_key(self, symbol: str, timeframe: str = None) -> str:
        """获取情绪历史数据Redis键名"""
        tf = timeframe or self.timeframe
        return f"tet:emotion_history:{tf}:{symbol.replace('/', '_')}"

    def _get_market_regime_redis_key(self, timeframe: str = None) -> str:
        """获取市场状态统计Redis键名"""
        tf = timeframe or self.timeframe
        timestamp = int(datetime.now().timestamp() / 900) * 900  # 15分钟对齐
        return f"tet:market_regime:{tf}:{timestamp}"

    def _get_emotion_stats_redis_key(self, timeframe: str = None) -> str:
        """获取情绪统计Redis键名"""
        tf = timeframe or self.timeframe
        return f"tet:emotion_stats:{tf}"

    async def _load_emotion_history_from_redis(self, symbol: str) -> None:
        """从Redis加载情绪历史数据"""
        try:
            redis_key = self._get_emotion_history_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)

            if cached_data:
                emotion_data = json.loads(cached_data)
                # 只加载emotion值，忽略时间戳和符号变化标志
                emotions = [item['emotion'] for item in emotion_data[-self.emotion_history_length:]]
                self.emotion_history[symbol] = emotions
                logger.debug(f"从Redis加载{symbol}情绪历史: {len(emotions)}个值")
            else:
                self.emotion_history[symbol] = []
                logger.debug(f"Redis中无{symbol}情绪历史数据，初始化空列表")
        except Exception as e:
            logger.warning(f"加载{symbol}情绪历史失败: {e}")
            self.emotion_history[symbol] = []

    async def _store_emotion_history_to_redis(self, symbol: str, emotion_value: float, sign_changed: bool) -> None:
        """存储情绪历史数据到Redis"""
        try:
            redis_key = self._get_emotion_history_redis_key(symbol)

            # 准备新的数据点
            new_entry = {
                "timestamp": datetime.now().isoformat(),
                "emotion": emotion_value,
                "sign_changed": sign_changed,
                "timeframe": self.timeframe
            }

            # 获取现有数据
            existing_data = []
            try:
                cached_data = await self.data_processor.redis_client.get(redis_key)
                if cached_data:
                    existing_data = json.loads(cached_data)
            except:
                pass

            # 添加新数据并保持限制长度
            existing_data.append(new_entry)
            max_stored_length = 50  # Redis中保存更多历史数据
            if len(existing_data) > max_stored_length:
                existing_data = existing_data[-max_stored_length:]

            # 存储到Redis，7天过期
            await self.data_processor.redis_client.setex(
                redis_key,
                7 * 24 * 3600,  # 7天
                json.dumps(existing_data)
            )

            logger.debug(f"已存储{symbol}情绪数据到Redis: {emotion_value:.3f}, 符号变化: {sign_changed}")

        except Exception as e:
            logger.warning(f"存储{symbol}情绪历史到Redis失败: {e}")

    async def _store_market_regime_statistics(self, regime_stats: Dict) -> None:
        """存储市场状态统计到Redis"""
        try:
            if not regime_stats:
                return

            redis_key = self._get_market_regime_redis_key()

            # 增强的市场状态数据
            enhanced_stats = {
                "timestamp": datetime.now().isoformat(),
                "timeframe": self.timeframe,
                "regime_distribution": regime_stats.get('regime_distribution', {}),
                "signal_distribution": regime_stats.get('signal_distribution', {}),
                "filtered_rate": regime_stats.get('filtered_rate', 0),
                "emotion_change_rate": regime_stats.get('emotion_change_rate', 0),
                "market_health": regime_stats.get('market_health', 'UNKNOWN'),
                # 新增字段
                "total_symbols_scanned": len(self.symbols),
                "symbols_with_signals": sum(regime_stats.get('signal_distribution', {}).values()),
                "dominant_regime": max(regime_stats.get('regime_distribution', {}).items(),
                                     key=lambda x: x[1], default=('UNCERTAIN', 0))[0]
            }

            # 存储到Redis，30天过期
            await self.data_processor.redis_client.setex(
                redis_key,
                30 * 24 * 3600,  # 30天
                json.dumps(enhanced_stats)
            )

            # 同时更新最新的市场状态快照
            latest_key = f"tet:market_regime:{self.timeframe}:latest"
            await self.data_processor.redis_client.setex(
                latest_key,
                24 * 3600,  # 24小时
                json.dumps(enhanced_stats)
            )

            logger.debug(f"已存储市场状态统计到Redis: 健康度={enhanced_stats['market_health']}, "
                        f"主导状态={enhanced_stats['dominant_regime']}")

        except Exception as e:
            logger.warning(f"存储市场状态统计到Redis失败: {e}")

    async def _store_emotion_statistics(self, signals: List[Dict]) -> None:
        """存储情绪统计数据到Redis"""
        try:
            if not signals:
                return

            # 计算情绪统计指标
            emotions = [signal.get('emotion_index', 0) for signal in signals if signal.get('emotion_index') is not None]
            if not emotions:
                return

            # 计算各种统计指标
            mean_emotion = np.mean(emotions)
            std_emotion = np.std(emotions)
            min_emotion = np.min(emotions)
            max_emotion = np.max(emotions)

            # 情绪方向统计
            positive_emotions = len([e for e in emotions if e > 0])
            negative_emotions = len([e for e in emotions if e < 0])
            neutral_emotions = len([e for e in emotions if e == 0])

            # 情绪变化检测
            emotion_changes = 0
            for signal in signals:
                if signal.get('emotion_sign_changed', False):
                    emotion_changes += 1

            emotion_stats = {
                "timestamp": datetime.now().isoformat(),
                "timeframe": self.timeframe,
                "mean_emotion": float(mean_emotion),
                "std_emotion": float(std_emotion),
                "min_emotion": float(min_emotion),
                "max_emotion": float(max_emotion),
                "positive_count": positive_emotions,
                "negative_count": negative_emotions,
                "neutral_count": neutral_emotions,
                "total_symbols": len(emotions),
                "change_rate": emotion_changes / len(signals) if len(signals) > 0 else 0,
                "volatility_level": "HIGH" if std_emotion > 0.5 else "MEDIUM" if std_emotion > 0.2 else "LOW",
                "sentiment_bias": "POSITIVE" if mean_emotion > 0.1 else "NEGATIVE" if mean_emotion < -0.1 else "NEUTRAL"
            }

            redis_key = self._get_emotion_stats_redis_key()
            await self.data_processor.redis_client.setex(
                redis_key,
                24 * 3600,  # 24小时
                json.dumps(emotion_stats)
            )

            logger.debug(f"已存储情绪统计数据: 平均={mean_emotion:.3f}, 标准差={std_emotion:.3f}, "
                        f"变化率={emotion_stats['change_rate']:.1%}")

        except Exception as e:
            logger.warning(f"存储情绪统计数据失败: {e}")
    

    def _meets_alert_criteria(self, signal_data: Dict) -> bool:
        """检查信号是否满足报警条件"""
        timing_value = abs(signal_data.get('timing_indicator', 0))
        confidence = signal_data.get('confidence', 0)
        signal_type = signal_data.get('signal_type', 'HOLD')

        # 排除HOLD信号，只对买卖信号发送通知
        if signal_type == 'HOLD':
            return False

        # 必须同时满足timing和置信度阈值
        return (timing_value >= self.alert_timing_threshold and
                confidence >= self.alert_confidence_threshold)

    def check_signal_change(self, symbol: str, new_signal: Dict) -> bool:
        """检查信号是否有变化"""
        if symbol not in self.last_signals:
            return True
        
        last_signal = self.last_signals[symbol]
        
        # 检查信号类型变化
        if new_signal['signal_type'] != last_signal['signal_type']:
            return True
        
        # 检查timing显著变化 (>0.2)
        timing_diff = abs(new_signal['timing_indicator'] - last_signal['timing_indicator'])
        if timing_diff > 0.05:
            return True
        
        return False

    def send_dingtalk_alert(self, symbol: str, signal_data: Dict):
        """发送钉钉告警 - 仅针对满足阈值条件的信号"""
        if not self.dingtalk:
            return
            
        # 只有满足报警阈值的信号才发送告警
        if not self._meets_alert_criteria(signal_data):
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal_data['signal_type'] == 'STRONG_BUY' else "📻"
        
        title = f"📊 邪修MACD信号 - {symbol}"
        
        text_lines = [
            f"## {signal_emoji} **{signal_data['signal_type']}**",
            f"**交易对:** {symbol}",
            f"**价格:** ${signal_data['price']:.6f}",
            f"**指标:** {signal_data['timing_indicator']:.3f}",
            f"**置信度:** {signal_data['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        # 发送钉钉告警 (60秒冷却时间避免刷屏，按交易对分别计时)
        self.dingtalk.send(title, text_lines, cooldown=60, symbol=symbol)

    def send_telegram_alert(self, symbol: str, signal_data: Dict):
        """发送Telegram告警 - 仅针对满足阈值条件的信号"""
        if not self.telegram:
            return
            
        # 只有满足报警阈值的信号才发送告警
        if not self._meets_alert_criteria(signal_data):
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal_data['signal_type'] == 'STRONG_BUY' else "📻"
        
        title = f"📊 邪修MACD信号 - {symbol}"
        
        text_lines = [
            f"## {signal_emoji} **{signal_data['signal_type']}**",
            f"**交易对:** {symbol}",
            f"**价格:** ${signal_data['price']:.6f}",
            f"**指标:** {signal_data['timing_indicator']:.3f}",
            f"**置信度:** {signal_data['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        # 发送Telegram告警 (60秒冷却时间避免刷屏，按交易对分别计时)
        self.telegram.send(title, text_lines, cooldown=60, symbol=symbol)

    def send_notification(self, symbol: str, signal_data: Dict):
        """发送通知 - 集成钉钉、Telegram告警"""
        # 发送钉钉告警
        self.send_dingtalk_alert(symbol, signal_data)
        
        # 发送Telegram告警
        self.send_telegram_alert(symbol, signal_data)
        
    def _get_signal_type_original_logic(self, timing_value: float) -> str:
        """
        使用与real_time_signals.py完全一致的信号判断逻辑（保留兼容性）
        """
        # 阈值设置（与real_time_signals.py第272-273行一致）
        strong_buy_threshold = 1.0
        strong_sell_threshold = -1.0

        # 信号判断逻辑（与real_time_signals.py第355-376行完全一致）
        if timing_value > strong_buy_threshold:  # timing > 1.0
            if timing_value > self.alert_timing_threshold:  # 使用1.6，与原脚本一致
                return 'STRONG_BUY'
            else:
                return 'BUY'
        elif timing_value < strong_sell_threshold:  # timing < -1.0
            if timing_value < -self.alert_timing_threshold:  # 使用-1.6，与原脚本一致
                return 'STRONG_SELL'
            else:
                return 'SELL'
        else:
            return 'HOLD'

    def _get_signal_type_tet_logic(self, anchored_trend: float, emotion_index: float,
                                  trend_score: float, timing_value: float,
                                  emotion_change_rate: float = 0.0,
                                  prev_timing: float = None,
                                  emotion_sign_changed: bool = False) -> str:
        """
        基于TET理论的信号判断逻辑 - 三重验证 + 全局情绪稳定性检查

        核心逻辑：
        - 情绪稳定性检查：当emotion_change_rate > 40%时，暂停所有信号（TET核心原则）
        - 多头开仓：Anchored-Trend > 0.5 AND Emotion < -0.5 AND Trend-Score > 0.3
        - 空头开仓：Anchored-Trend < -0.5 AND Emotion > 0.5 AND Trend-Score < -0.3
        - 强度基于timing_value确定
        """
        # TET核心原则：只在情绪稳定期评估趋势（论文Section 4）
        """
        if emotion_change_rate > 0.4:  # 40%阈值
            logger.info(f"⏸️ TET情绪稳定性检查: 转折率{emotion_change_rate:.1%} > 40%，暂停信号生成")
            return 'HOLD'
        """
        # TET三重验证条件（考虑多空市场不对称性）
        # 修复：增加趋势方向双重确认，防止"买在山顶卖在谷底"
        long_conditions = (
            anchored_trend > self.tet_long_trend_threshold and    # 多头锚定趋势阈值
            emotion_index < -self.tet_oversold_threshold and      # 超卖状态（低情绪期）
            trend_score > 0.3 and                                 # 原始趋势确认
            # ✅ 修复关键：锚定趋势和当前趋势方向必须一致（都向上）
            anchored_trend > 0 and trend_score > 0                # 防止在下跌时买入
        )

        short_conditions = (
            anchored_trend < -self.tet_short_trend_threshold and  # 空头锚定趋势阈值（更低）
            emotion_index > self.tet_overbought_threshold and     # 超买状态
            trend_score < -0.3 and                                # 原始下跌趋势确认
            # ✅ 修复关键：锚定趋势和当前趋势方向必须一致（都向下）
            anchored_trend < 0 and trend_score < 0                # 防止在上涨时卖出
        )

        # 根据timing强度确定信号等级
        if long_conditions:
            if timing_value > 1.5:        # 极强信号
                return 'STRONG_BUY'
            elif timing_value > 1.0:      # 强信号
                return 'BUY'
            else:                         # 弱信号，过滤
                return 'HOLD'

        elif short_conditions:
            if timing_value < -1.5:       # 极强卖出信号
                return 'STRONG_SELL'
            elif timing_value < -1.0:     # 强卖出信号
                return 'SELL'
            else:                         # 弱信号，过滤
                return 'HOLD'
        else:
            return 'HOLD'

    def _get_confirm_timeframe(self, primary_timeframe: str) -> str:
        """根据主时间框架动态选择确认时间框架"""
        timeframe_hierarchy = {
            '1m': '5m',
            '3m': '15m',
            '5m': '15m',
            '15m': '1h',
            '30m': '2h',
            '1h': '4h',
            '2h': '6h',
            '4h': '1d',
            '6h': '1d',
            '12h': '1d',
            '1d': '3d',
            '3d': '1w',
            '1w': '1M'
        }
        return timeframe_hierarchy.get(primary_timeframe, '1h')

    def _get_background_timeframe(self, primary_timeframe: str) -> str:
        """根据主时间框架动态选择背景时间框架"""
        timeframe_hierarchy = {
            '1m': '15m',
            '3m': '1h',
            '5m': '1h',
            '15m': '4h',
            '30m': '4h',
            '1h': '1d',
            '2h': '1d',
            '4h': '1d',
            '6h': '3d',
            '12h': '1w',
            '1d': '1w',
            '3d': '1M',
            '1w': '3M'
        }
        return timeframe_hierarchy.get(primary_timeframe, '4h')

    async def _detect_emotion_sign_change(self, symbol: str, current_emotion: float) -> bool:
        """检测情绪符号变化（TET锚定机制核心）- 增强Redis持久化版本"""
        # 从Redis加载历史数据（如果内存中没有）
        if symbol not in self.emotion_history:
            await self._load_emotion_history_from_redis(symbol)

        history = self.emotion_history[symbol]

        # 添加当前值
        history.append(current_emotion)
        if len(history) > self.emotion_history_length:
            history.pop(0)

        # 需要至少2个值来检测变化
        if len(history) < 2:
            return False

        # 检测符号变化
        prev_emotion = history[-2]
        current_emotion = history[-1]

        # 符号变化：从正变负或从负变正
        sign_changed = (prev_emotion > 0 and current_emotion < 0) or (prev_emotion < 0 and current_emotion > 0)

        # 异步存储到Redis（不阻塞主流程）
        asyncio.create_task(self._store_emotion_history_to_redis(symbol, current_emotion, sign_changed))

        return sign_changed

    def _calculate_emotion_volatility(self, symbol: str) -> float:
        """计算情绪波动率（用于regime识别）"""
        if symbol not in self.emotion_history or len(self.emotion_history[symbol]) < 3:
            return 0.0

        emotions = self.emotion_history[symbol]
        if len(emotions) < 2:
            return 0.0

        # 计算标准差
        mean_emotion = sum(emotions) / len(emotions)
        variance = sum((e - mean_emotion) ** 2 for e in emotions) / len(emotions)
        return variance ** 0.5

    def _calculate_emotion_turn_rate(self, symbol: str) -> float:
        """计算情绪转折率 - TET理论核心指标"""
        if symbol not in self.emotion_history or len(self.emotion_history[symbol]) < 4:
            return 0.0

        emotions = self.emotion_history[symbol]
        if len(emotions) < 4:
            return 0.0

        # 计算最近4个点的符号变化次数
        sign_changes = 0
        for i in range(1, len(emotions)):
            prev_sign = 1 if emotions[i-1] > 0 else -1 if emotions[i-1] < 0 else 0
            curr_sign = 1 if emotions[i] > 0 else -1 if emotions[i] < 0 else 0

            if prev_sign != 0 and curr_sign != 0 and prev_sign != curr_sign:
                sign_changes += 1

        # 转折率 = 符号变化次数 / (总点数 - 1)
        turn_rate = sign_changes / (len(emotions) - 1) if len(emotions) > 1 else 0
        return turn_rate

    async def _calculate_global_emotion_turn_rate(self, signals: List[Dict]) -> float:
        """计算全局情绪转折率"""
        try:
            if not signals:
                return 0.0

            total_symbols = 0
            total_turn_rate = 0.0

            for signal in signals:
                symbol = signal.get('symbol', '')
                if symbol and symbol in self.emotion_history:
                    symbol_turn_rate = self._calculate_emotion_turn_rate(symbol)
                    if symbol_turn_rate > 0:
                        total_turn_rate += symbol_turn_rate
                        total_symbols += 1

            global_turn_rate = total_turn_rate / total_symbols if total_symbols > 0 else 0.0

            # 存储全局转折率历史
            await self._store_global_turn_rate(global_turn_rate)

            return global_turn_rate

        except Exception as e:
            logger.warning(f"计算全局情绪转折率失败: {e}")
            return 0.0

    async def _store_global_turn_rate(self, turn_rate: float) -> None:
        """存储全局情绪转折率历史"""
        try:
            redis_key = f"tet:global_turn_rate:{self.timeframe}"

            # 获取现有历史数据
            existing_data = []
            try:
                cached_data = await self.data_processor.redis_client.get(redis_key)
                if cached_data:
                    existing_data = json.loads(cached_data)
            except:
                pass

            # 添加新数据点
            new_entry = {
                "timestamp": datetime.now().isoformat(),
                "turn_rate": turn_rate,
                "timeframe": self.timeframe
            }

            existing_data.append(new_entry)

            # 保持最近100个数据点
            if len(existing_data) > 100:
                existing_data = existing_data[-100:]

            # 存储到Redis，7天过期
            await self.data_processor.redis_client.setex(
                redis_key,
                7 * 24 * 3600,
                json.dumps(existing_data)
            )

            logger.debug(f"已存储全局转折率: {turn_rate:.3f}")

        except Exception as e:
            logger.warning(f"存储全局转折率失败: {e}")

    def detect_market_regime(self, trend_score: float, anchored_trend: float,
                           emotion_volatility: float, symbol: str = "MARKET") -> str:
        """
        市场状态识别 - 基于TET理论的Bull/Bear/Ranging/Transition分类

        Args:
            trend_score: 原始趋势分数
            anchored_trend: 锚定趋势分数
            emotion_volatility: 情绪波动率
            symbol: 标的符号（用于缓存）

        Returns:
            'BULL', 'BEAR', 'RANGING', 'TRANSITION'
        """
        # 检查缓存
        cache_key = f"{symbol}_{int(time.time() / self.regime_cache_ttl)}"
        if cache_key in self.market_regime_cache:
            return self.market_regime_cache[cache_key]

        # 计算历史波动率基准（最小改动：用最近窗口近似，替代固定常量）
        # 若情绪历史不足，回退到0.3
        historical_std = 0.3
        try:
            if symbol in self.emotion_history and len(self.emotion_history[symbol]) >= 10:
                window = min(30, len(self.emotion_history[symbol]))
                recent = self.emotion_history[symbol][-window:]
                mean_e = sum(recent) / len(recent)
                var_e = sum((e - mean_e) ** 2 for e in recent) / len(recent)
                est_std = var_e ** 0.5
                # 若估计值合理，则采用估计值与默认值的平滑组合，避免突变
                historical_std = max(0.1, 0.5 * 0.3 + 0.5 * est_std)
        except Exception:
            pass

        # TET理论Regime分类
        regime = 'UNCERTAIN'

        # Bull Regime: 趋势强 + 锚定强 + 情绪稳定
        if (trend_score > 0.5 and
            anchored_trend > 0.5 and
            emotion_volatility < historical_std):
            regime = 'BULL'
            logger.info(f"🟢 {symbol}: BULL状态识别 - 趋势:{trend_score:.3f}, 锚定:{anchored_trend:.3f}, 情绪波动:{emotion_volatility:.3f}")

        # Bear Regime: 趋势弱 + 锚定弱 + 可能情绪偏多
        elif (trend_score < -0.5 and
              anchored_trend < -0.5):
            regime = 'BEAR'
            logger.info(f"🔴 {symbol}: BEAR状态识别 - 趋势:{trend_score:.3f}, 锚定:{anchored_trend:.3f}")

        # Ranging Regime（最小改动）：更贴近期望——低趋势 + 低波动
        elif (abs(trend_score) < 0.3 and
              abs(anchored_trend) < 0.3 and
              emotion_volatility < historical_std):
            regime = 'RANGING'
            logger.info(f"📊 {symbol}: RANGING状态识别 - 低趋势低波动 | 趋势:{trend_score:.3f}, 锚定:{anchored_trend:.3f}, 波动:{emotion_volatility:.3f} 基线:{historical_std:.3f}")

        # Transition Regime: 趋势与锚定分歧 + 情绪接近零
        elif (abs(trend_score - anchored_trend) > 0.5):
            regime = 'TRANSITION'
            logger.info(f"🔄 {symbol}: TRANSITION状态识别 - 趋势分歧:{abs(trend_score - anchored_trend):.3f}")

        else:
            regime = 'UNCERTAIN'
            logger.info(f"⚪ {symbol}: UNCERTAIN状态 - 趋势:{trend_score:.3f}, 锚定:{anchored_trend:.3f}, 波动:{emotion_volatility:.3f}")

        # 缓存结果
        self.market_regime_cache[cache_key] = regime
        return regime

    async def _calculate_single_timeframe_signal(self, symbol: str, timeframe: str) -> Optional[Dict]:
        """计算单个时间框架的信号"""
        try:
            # 加载指定时间框架的数据
            market_data = await self.load_cached_data_for_timeframe(symbol, timeframe)
            if not market_data:
                logger.debug(f"{symbol}[{timeframe}]: 无法加载市场数据")
                return None

            # 计算技术指标
            # 计算技术指标（根据开关决定是否引入增强数据）
            if getattr(self.ti, 'enable_enhanced_indicators', False):
                try:
                    prices = market_data['close']
                    high = market_data['high']
                    low = market_data['low']

                    def align_to_base(arr: np.ndarray, base_len: int) -> Optional[np.ndarray]:
                        try:
                            if arr is None:
                                return None
                            arr = np.asarray(arr, dtype=np.float64)
                            n = len(arr)
                            if n == 0:
                                return None
                            if n >= base_len:
                                return arr[-base_len:]
                            out = np.zeros(base_len, dtype=np.float64)
                            out[-n:] = arr
                            return out
                        except Exception:
                            return None

                    # 方案1优化：使用已加载的market_data，避免重复API调用
                    # 只从Redis异步获取增强数据（OI、清算、订单流）
                    binance_symbol = symbol.replace('/', '').upper()

                    # 并行获取所有增强数据以提升性能
                    oi_task = self.data_processor.fetch_oi_data_for_calculation(symbol, days=7)
                    liq_task = self.data_processor.fetch_liquidation_data_for_calculation(binance_symbol, hours=48)
                    of_task = self.data_processor.fetch_order_flow_data_for_calculation(binance_symbol, hours=48)

                    oi_data, liquidation_data_raw, order_flow_data_raw = await asyncio.gather(
                        oi_task, liq_task, of_task, return_exceptions=True
                    )

                    # 构建增强数据对象（使用已缓存的OHLCV数据，不再重复获取）
                    enhanced = {
                        'ohlcv': market_data,
                        'oi': oi_data if not isinstance(oi_data, Exception) else {'timestamps': np.array([]), 'values': np.array([]), 'count': 0},
                        'liquidation': liquidation_data_raw if not isinstance(liquidation_data_raw, Exception) else {
                            'long': {'timestamps': np.array([]), 'values': np.array([])},
                            'short': {'timestamps': np.array([]), 'values': np.array([])},
                            'timestamps': np.array([]),
                        },
                        'order_flow': order_flow_data_raw if not isinstance(order_flow_data_raw, Exception) else {
                            'depth_0': {'timestamps': np.array([]), 'buy_volume': np.array([]), 'sell_volume': np.array([])},
                            'timestamps': np.array([]),
                        }
                    }

                    of = enhanced.get('order_flow', {}) if enhanced else {}
                    depth0 = of.get('depth_0', {})
                    buy_volume = align_to_base(depth0.get('buy_volume', None), len(prices)) if depth0 else None
                    sell_volume = align_to_base(depth0.get('sell_volume', None), len(prices)) if depth0 else None
                    bid_depth = buy_volume
                    ask_depth = sell_volume

                    order_flow_data = None
                    if buy_volume is not None and sell_volume is not None:
                        order_flow_data = {
                            'buy_volume': buy_volume,
                            'sell_volume': sell_volume,
                            'bid_depth': bid_depth if bid_depth is not None else np.zeros(len(prices)),
                            'ask_depth': ask_depth if ask_depth is not None else np.zeros(len(prices)),
                        }

                    liq = enhanced.get('liquidation', {}) if enhanced else {}
                    long_vals = None
                    short_vals = None
                    if liq:
                        long_vals = liq.get('long', {}).get('values')
                        short_vals = liq.get('short', {}).get('values')
                    long_liq = align_to_base(long_vals, len(prices)) if long_vals is not None else None
                    short_liq = align_to_base(short_vals, len(prices)) if short_vals is not None else None

                    liquidation_data = None
                    if long_liq is not None and short_liq is not None:
                        liquidation_data = {
                            'long_liquidations': long_liq,
                            'short_liquidations': short_liq,
                        }

                    oi = enhanced.get('oi', {}) if enhanced else {}
                    oi_values = align_to_base(oi.get('values', None), len(prices)) if oi else None

                    trend_score = self.ti.calculate_enhanced_trend_score(prices, oi_data=oi_values)
                    emotion_index = self.ti.calculate_enhanced_emotion_index(high, low, prices,
                                                                            order_flow_data=order_flow_data,
                                                                            liquidation_data=liquidation_data)

                    anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
                    timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)

                    indicators = {
                        'trend_score': trend_score,
                        'emotion_index': emotion_index,
                        'anchored_trend': anchored_trend,
                        'timing_indicator': timing_indicator,
                        'data_points': len(prices)
                    }

                except Exception as e:
                    logger.warning(f"{symbol}[{timeframe}]: 增强指标计算失败，将回退到标准指标计算: {e}")
                    indicators = self.calculate_indicators_original_logic(market_data)
            else:
                indicators = self.calculate_indicators_original_logic(market_data)
            if not indicators:
                logger.debug(f"{symbol}[{timeframe}]: 指标计算失败")
                return None

            # 提取最新信号
            signal_data = await self._extract_latest_signal(symbol, indicators, market_data)
            if not signal_data:
                logger.debug(f"{symbol}[{timeframe}]: 信号提取失败")
                return None

            # 添加时间框架标识
            signal_data['timeframe'] = timeframe
            
            return signal_data

        except Exception as e:
            logger.error(f"{symbol}[{timeframe}]: 单时间框架信号计算失败: {e}")
            return None

    
    async def load_cached_data(self, symbol: str) -> Optional[Dict]:
        """从Redis加载缓存的K线数据"""
        return await self.load_cached_data_for_timeframe(symbol, self.timeframe)

    async def load_cached_data_for_timeframe(self, symbol: str, timeframe: str) -> Optional[Dict]:
        """从Redis加载指定时间框架的K线数据"""
        try:
            redis_key = self._get_kline_redis_key(symbol, timeframe)
            cached_data = await self.data_processor.redis_client.get(redis_key)

            if not cached_data:
                logger.warning(f"{symbol}[{timeframe}]: 未找到缓存数据")
                return None

            data_info = json.loads(cached_data)

            # 检查数据是否过期（超过5分钟）
            last_update = datetime.fromisoformat(data_info['last_update'])
            if datetime.now() - last_update > timedelta(minutes=15):
                age_minutes = (datetime.now() - last_update).total_seconds() / 60
                logger.warning(f"{symbol}[{timeframe}]: 缓存数据过期({age_minutes:.1f}分钟)")
                return None

            # 检查内存缓存
            cache_key = f"{symbol}_{timeframe}_{data_info['last_update']}"
            if cache_key in self.preload_cache:
                cache_data, cache_time = self.preload_cache[cache_key]
                if time.time() - cache_time < self.cache_ttl:
                    return cache_data

            # 解析OHLCV数据
            df = pd.read_json(StringIO(data_info['ohlcv_data']), orient='index')
            df.index = pd.to_datetime(df.index)
            df.sort_index(inplace=True)

            # 转换为与real_time_signals.py兼容的格式
            processed_data = self.data_processor.process_market_data(df)

            # 存入内存缓存
            self.preload_cache[cache_key] = (processed_data, time.time())

            return processed_data

        except Exception as e:
            logger.error(f"{symbol}[{timeframe}]: 加载缓存数据失败: {e}")
            return None
    
    def calculate_indicators_original_logic(self, market_data: Dict) -> Optional[Dict]:
        """
        使用与real_time_signals.py完全相同的指标计算逻辑
        不使用TET框架的封装方法，直接使用原始组件
        """
        try:
            if not market_data or 'close' not in market_data:
                return None

            data_len = len(market_data['close'])
            if data_len < 50:
                return None

            # 与real_time_signals.py第170-175行完全一致的计算流程
            prices = market_data['close']
            high = market_data['high']
            low = market_data['low']

            # 计算指标 - 与原脚本逻辑完全一致
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)

            return {
                'trend_score': trend_score,
                'emotion_index': emotion_index,
                'anchored_trend': anchored_trend,
                'timing_indicator': timing_indicator,
                'data_points': data_len
            }

        except Exception as e:
            logger.error(f"指标计算失败: {e}")
            return None

    async def calculate_signal_for_symbol(self, symbol: str) -> Optional[Dict]:
        """为单个交易对计算信号 - 增强版本含多时间框架过滤"""
        try:
            # 计算主时间框架信号
            primary_signal = await self._calculate_single_timeframe_signal(symbol, self.timeframe)
            if not primary_signal:
                return None

            # 计算确认时间框架信号
            confirm_signal = await self._calculate_single_timeframe_signal(symbol, self.confirm_timeframe)

            # 应用TET增强过滤
            enhanced_signal = await self._apply_enhanced_filters(symbol, primary_signal, confirm_signal)

            return enhanced_signal

        except Exception as e:
            logger.error(f"{symbol}: 信号计算失败: {e}")
            return None
    
    async def _extract_latest_signal(self, symbol: str, indicators: Dict, market_data: Dict = None) -> Dict:
        """提取最新的信号信息 - 增强TET理论支持"""
        try:
            # 获取最新的有效值
            timing_indicator = indicators['timing_indicator']
            anchored_trend = indicators['anchored_trend']
            emotion_index = indicators['emotion_index']
            trend_score = indicators.get('trend_score', anchored_trend)  # 如果没有原始趋势，使用锚定趋势

            # 找到最新的非NaN值，确保数组边界安全
            latest_idx = -1
            array_len = len(timing_indicator)

            # 确保所有指标数组长度一致
            if len(anchored_trend) != array_len or len(emotion_index) != array_len:
                raise ValueError(f"指标数组长度不一致: timing={array_len}, trend={len(anchored_trend)}, emotion={len(emotion_index)}")

            for i in range(array_len - 1, -1, -1):
                if i >= array_len:
                    continue
                try:
                    if not np.isnan(timing_indicator[i]) and not np.isnan(anchored_trend[i]) and not np.isnan(emotion_index[i]):
                        latest_idx = i
                        break
                except IndexError as e:
                    logger.warning(f"{symbol}: 数组访问越界 i={i}, len={array_len}: {e}")
                    continue

            if latest_idx == -1:
                raise ValueError("未找到有效的信号数据")

            # 安全的数组访问
            try:
                timing_value = float(timing_indicator[latest_idx])
                anchored_value = float(anchored_trend[latest_idx])
                emotion_value = float(emotion_index[latest_idx])
                trend_value = float(trend_score[latest_idx]) if hasattr(trend_score, '__getitem__') else float(trend_score)
            except IndexError as e:
                raise ValueError(f"访问索引{latest_idx}失败，数组长度{array_len}: {e}")

            # 获取最新价格
            latest_price = 0.0
            if market_data and 'close' in market_data:
                close_prices = market_data['close']
                close_len = len(close_prices)
                try:
                    if latest_idx < close_len and latest_idx >= 0:
                        latest_price = float(close_prices[latest_idx])
                    elif close_len > 0:
                        latest_price = float(close_prices[-1])
                    else:
                        logger.warning(f"{symbol}: 价格数据为空")
                        latest_price = 0.0
                except (IndexError, ValueError) as e:
                    logger.warning(f"{symbol}: 价格提取失败 idx={latest_idx}, close_len={close_len}: {e}")
                    latest_price = 0.0

            # 计算上一个bar的timing用于上/下穿判断
            prev_timing = None
            if latest_idx - 1 >= 0:
                try:
                    prev_timing = float(timing_indicator[latest_idx - 1])
                except Exception:
                    prev_timing = None

            crossed_buy_up = False
            crossed_sell_down = False
            if prev_timing is not None and not np.isnan(prev_timing):
                crossed_buy_up = (timing_value > self.strong_buy_threshold and prev_timing <= self.strong_buy_threshold)
                crossed_sell_down = (timing_value < self.strong_sell_threshold and prev_timing >= self.strong_sell_threshold)

            # 记录当前bar时间与索引，便于冷却与去重
            bar_time = None
            if market_data and 'datetime' in market_data:
                try:
                    bar_time = market_data['datetime'][latest_idx]
                except Exception:
                    bar_time = None
            bar_index = latest_idx

            # TET理论增强：检测情绪符号变化
            emotion_sign_changed = await self._detect_emotion_sign_change(symbol, emotion_value)

            # 计算情绪波动率
            emotion_volatility = self._calculate_emotion_volatility(symbol)

            # 识别市场状态
            market_regime = self.detect_market_regime(trend_value, anchored_value, emotion_volatility, symbol)

            # 根据配置选择信号判断逻辑
            if self.use_tet_logic:
                signal_type = self._get_signal_type_tet_logic(
                    anchored_value, emotion_value, trend_value, timing_value,
                    self.current_emotion_change_rate,
                    prev_timing=prev_timing,
                    emotion_sign_changed=emotion_sign_changed
                )
                explanation = self.generate_explanation_tet_logic(timing_value, anchored_value, emotion_value,
                                                                trend_value, signal_type, market_regime, emotion_sign_changed)
            else:
                signal_type = self._get_signal_type_original_logic(timing_value)
                explanation = self.generate_explanation_original_logic(timing_value, anchored_value, emotion_value, signal_type)

            # 计算置信度 - 与real_time_signals.py第383行完全一致
            confidence = min(abs(timing_value) / 2.0, 1.0) * 100

            signal_result = {
                "symbol": symbol,
                "timing_indicator": timing_value,
                "anchored_trend": anchored_value,
                "emotion_index": emotion_value,
                "trend_score": trend_value,  # 添加原始趋势
                "signal_type": signal_type,
                "signal_strength": abs(timing_value),
                "confidence": confidence,
                "explanation": explanation,
                "price": latest_price,
                "calculated_at": datetime.now().isoformat(),
                "data_points": len(timing_indicator),
                # TET理论增强字段
                "market_regime": market_regime,
                "emotion_sign_changed": emotion_sign_changed,
                "emotion_volatility": emotion_volatility,
                "tet_mode": self.use_tet_logic,
                # 回测一致的过渡字段
                "prev_timing": prev_timing,
                "crossed_buy_up": crossed_buy_up,
                "crossed_sell_down": crossed_sell_down,
                "bar_time": bar_time,
                "bar_index": bar_index
            }

            return signal_result

        except Exception as e:
            logger.error(f"{symbol}: 提取信号失败: {e}")
            return None
    
    async def _apply_enhanced_filters(self, symbol: str, primary_signal: Dict, confirm_signal: Optional[Dict] = None) -> Optional[Dict]:
        """应用TET理论增强过滤机制"""
        try:
            if not primary_signal:
                return None

            timing_value = primary_signal.get('timing_indicator', 0)
            anchored_trend = primary_signal.get('anchored_trend', 0)
            emotion_index = primary_signal.get('emotion_index', 0)
            signal_type = primary_signal.get('signal_type', 'HOLD')
            market_regime = primary_signal.get('market_regime', 'UNCERTAIN')

            # TET理论过滤：根据市场状态调整策略
            regime_ok = self._check_regime_filter(signal_type, market_regime, symbol)
            if not regime_ok:
                logger.info(f"🚫 {symbol}: TET市场状态过滤生效 - {signal_type} → HOLD (状态: {market_regime})")
                primary_signal['signal_type'] = 'HOLD'
                primary_signal['explanation'] += f" [TET过滤: {market_regime}状态不宜开仓]"
                return primary_signal

            # 1. 多时间框架对齐过滤 - TET增强版
            multi_tf_ok = await self._apply_multi_timeframe_filters(symbol, primary_signal, confirm_signal)
            if not multi_tf_ok:
                return primary_signal

            # 2. TET信号时机过滤
            signal_timing_ok = self._check_tet_signal_timing(symbol, primary_signal)
            if not signal_timing_ok:
                logger.debug(f"{symbol}: TET信号时机不佳, 过滤信号")
                primary_signal['signal_type'] = 'HOLD'
                primary_signal['explanation'] += f" [TET过滤: 信号时机不佳]"
                return primary_signal

            # 所有过滤都通过，返回增强后的信号
            primary_signal['filtered'] = True
            primary_signal['explanation'] += f" [TET增强过滤: 通过]"
            return primary_signal

        except Exception as e:
            logger.error(f"{symbol}: TET增强过滤失败: {e}")
            return primary_signal

    def _check_regime_filter(self, signal_type: str, market_regime: str, symbol: str) -> bool:
        """TET市场状态过滤"""
        if signal_type not in ['STRONG_BUY', 'BUY', 'STRONG_SELL', 'SELL']:
            return True

        # Bull regime: 积极开仓
        if market_regime == 'BULL':
            logger.info(f"🟢 {symbol}: Bull市场状态，允许{signal_type}信号")
            return True

        # Bear regime: 避免买入，允许卖出
        elif market_regime == 'BEAR':
            if signal_type in ['STRONG_BUY', 'BUY']:
                logger.info(f"🔴 {symbol}: Bear市场避免买入，过滤{signal_type}信号")
                return False
            else:
                logger.info(f"🟡 {symbol}: Bear市场允许{signal_type}信号")
            return True

        # Ranging regime: 减少交易
        elif market_regime == 'RANGING':
            logger.info(f"📊 {symbol}: Ranging市场减少交易，过滤{signal_type}信号")
            return False

        # Transition regime: 等待确认
        elif market_regime == 'TRANSITION':
            logger.info(f"🔄 {symbol}: Transition期等待确认，过滤{signal_type}信号")
            return False

        # Uncertain: 保守处理
        else:
            is_strong_signal = signal_type in ['STRONG_BUY', 'STRONG_SELL']
            if is_strong_signal:
                logger.info(f"⚪ {symbol}: Uncertain市场只允许强信号，通过{signal_type}")
            else:
                logger.info(f"⚫ {symbol}: Uncertain市场过滤弱信号{signal_type}")
            return is_strong_signal

    async def _apply_multi_timeframe_filters(self, symbol: str, primary_signal: Dict,
                                           confirm_signal: Optional[Dict] = None) -> bool:
        """TET多时间框架验证"""
        signal_type = primary_signal.get('signal_type', 'HOLD')

        if signal_type not in ['STRONG_BUY', 'BUY', 'STRONG_SELL', 'SELL']:
            return True

        # 1. 确认时间框架检查（动态选择）
        if confirm_signal:
            confirm_anchored_trend = confirm_signal.get('anchored_trend', 0)
            confirm_trend_score = confirm_signal.get('trend_score', confirm_anchored_trend)

            if signal_type in ['STRONG_BUY', 'BUY']:
                if confirm_anchored_trend < 0.3:  # 确认时间框架锚定趋势支持
                    logger.info(f"📉 {symbol}: {self.confirm_timeframe}锚定趋势不足 ({confirm_anchored_trend:.3f} < 0.3)")
                    primary_signal['explanation'] += f" [过滤: {self.confirm_timeframe}趋势不支持]"
                    return False

        # 2. 背景时间框架检查（动态选择）- 更重要的大周期过滤
        background_signal = await self._calculate_single_timeframe_signal(symbol, self.background_timeframe)
        if background_signal:
            bg_anchored_trend = background_signal.get('anchored_trend', 0)
            bg_regime = background_signal.get('market_regime', 'UNCERTAIN')

            if signal_type in ['STRONG_BUY', 'BUY']:
                # 背景时间框架必须不是明确下跌趋势
                if bg_anchored_trend < -0.3:
                    logger.info(f"📊 {symbol}: {self.background_timeframe}背景趋势下跌 ({bg_anchored_trend:.3f} < -0.3)")
                    primary_signal['explanation'] += f" [过滤: {self.background_timeframe}背景下跌]"
                    return False

                # 背景时间框架不能是熊市状态
                if bg_regime == 'BEAR':
                    logger.info(f"🐻 {symbol}: {self.background_timeframe}熊市背景过滤")
                    primary_signal['explanation'] += f" [过滤: {self.background_timeframe}熊市背景]"
                    return False

        return True

    def _check_tet_signal_timing(self, symbol: str, signal_data: Dict) -> bool:
        """TET信号时机检查 - 连续信号或情绪转折"""
        signal_type = signal_data.get('signal_type', 'HOLD')
        emotion_sign_changed = signal_data.get('emotion_sign_changed', False)

        if signal_type not in ['STRONG_BUY', 'BUY', 'STRONG_SELL', 'SELL']:
            return True

        # TET理论：情绪符号变化时是最佳时机
        if emotion_sign_changed:
            logger.info(f"⚡ {symbol}: 情绪转折时机检测到，优先开仓 (TET核心)")
            return True

        # 否则需要连续信号确认
        consecutive_ok = self._check_consecutive_signals(symbol, signal_data)
        if not consecutive_ok:
            logger.info(f"⏰ {symbol}: 非情绪转折期，需要连续信号确认")
        return consecutive_ok


    def _check_consecutive_signals(self, symbol: str, signal_data: Dict) -> bool:
        """检查连续信号要求"""
        try:
            signal_type = signal_data.get('signal_type', 'HOLD')

            if signal_type not in ['STRONG_BUY', 'BUY', 'STRONG_SELL', 'SELL']:
                return True  # HOLD信号不需要连续检查

            # 初始化计数器
            if symbol not in self.consecutive_signal_count:
                self.consecutive_signal_count[symbol] = {'type': signal_type, 'count': 1}
                return False  # 第一次信号不满足连续要求

            last_signal = self.consecutive_signal_count[symbol]

            # 检查是否与上次信号一致
            if last_signal['type'] == signal_type:
                last_signal['count'] += 1
            else:
                # 信号类型改变，重新计数
                last_signal['type'] = signal_type
                last_signal['count'] = 1

            # 检查是否达到连续要求
            return last_signal['count'] >= self.consecutive_signals_required

        except Exception as e:
            logger.error(f"{symbol}: 连续信号检查失败: {e}")
            return True


    def generate_explanation_original_logic(self, timing: float, trend: float, emotion: float, signal_type: str) -> str:
        """生成与real_time_signals.py完全一致的解释"""
        trend_desc = "uptrend" if trend > 0.3 else "downtrend" if trend < -0.3 else "sideways"
        emotion_desc = "overbought" if emotion > 0.3 else "oversold" if emotion < -0.3 else "neutral"

        if signal_type in ['STRONG_BUY', 'BUY']:
            return f"买入信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        elif signal_type in ['STRONG_SELL', 'SELL']:
            return f"卖出信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        else:
            return f"持有: 时机指标{timing:.3f}，信号不够强"

    def generate_explanation_tet_logic(self, timing: float, anchored_trend: float, emotion: float,
                                     trend_score: float, signal_type: str, market_regime: str,
                                     emotion_sign_changed: bool) -> str:
        """基于TET理论生成详细解释"""

        # 基础状态描述
        trend_desc = "强上涨" if anchored_trend > 0.5 else "强下跌" if anchored_trend < -0.5 else "震荡"
        emotion_desc = "超买" if emotion > 0.5 else "超卖" if emotion < -0.5 else "中性"

        # TET三重验证状态
        tet_conditions = []
        if anchored_trend > 0.5:
            tet_conditions.append("✓锚定趋势强")
        elif anchored_trend < -0.5:
            tet_conditions.append("✓锚定下跌强")
        else:
            tet_conditions.append("✗锚定趋势弱")

        if emotion < -0.5:
            tet_conditions.append("✓超卖状态")
        elif emotion > 0.5:
            tet_conditions.append("✓超买状态")
        else:
            tet_conditions.append("✗情绪中性")

        if trend_score > 0.3:
            tet_conditions.append("✓原始趋势确认")
        elif trend_score < -0.3:
            tet_conditions.append("✓原始下跌确认")
        else:
            tet_conditions.append("✗原始趋势弱")

        # 生成解释
        base_explanation = f"TET {signal_type}: {trend_desc}+{emotion_desc} [Regime: {market_regime}]"

        if signal_type in ['STRONG_BUY', 'BUY']:
            detailed = f"买入条件: {', '.join(tet_conditions)}"
            if emotion_sign_changed:
                detailed += " [情绪转折时机]"
        elif signal_type in ['STRONG_SELL', 'SELL']:
            detailed = f"卖出条件: {', '.join(tet_conditions)}"
            if emotion_sign_changed:
                detailed += " [情绪转折时机]"
        else:
            detailed = f"持有: TET三重验证未通过 - {', '.join(tet_conditions)}"

        return f"{base_explanation} | {detailed} | timing: {timing:.3f}"
    
    async def store_signal_result(self, symbol: str, signal_data: Dict):
        """存储信号结果到Redis并检查是否需要发送通知"""
        try:
            redis_key = self._get_signal_redis_key(symbol)
            
            # 转换为可JSON序列化的字典（处理Timestamp/np类型）
            def _to_json_safe(v):
                try:
                    import numpy as _np
                    import pandas as _pd
                except Exception:
                    _np = None
                    _pd = None
                # pandas.Timestamp 或 numpy.datetime64
                if (_pd is not None and isinstance(v, _pd.Timestamp)):
                    return v.isoformat()
                try:
                    from datetime import datetime as _dt
                    if isinstance(v, _dt):
                        return v.isoformat()
                except Exception:
                    pass
                if _np is not None:
                    if isinstance(v, _np.datetime64):
                        try:
                            return str(v.astype('datetime64[ms]'))
                        except Exception:
                            return str(v)
                    if isinstance(v, (_np.floating, _np.float64, _np.float32)):
                        return float(v)
                    if isinstance(v, (_np.integer, _np.int64, _np.int32)):
                        return int(v)
                    if isinstance(v, _np.bool_):
                        return bool(v)
                    # 数组转列表
                    if isinstance(v, _np.ndarray):
                        return [ _to_json_safe(x) for x in v.tolist() ]
                return v

            safe_signal_data = {k: _to_json_safe(v) for k, v in signal_data.items()}

            # 存储信号数据（1小时过期）
            await self.data_processor.redis_client.setex(
                redis_key, 3600, json.dumps(safe_signal_data)
            )
            
            # 使用Recorder记录历史信号（最小侵入，失败不影响主流程）
            try:
                if self.recorder is not None:
                    from core.signal_recorder import SignalRecord
                    ts = signal_data.get("calculated_at") or datetime.now().isoformat()
                    rec = SignalRecord(
                        timestamp=ts,
                        symbol=symbol,
                        timeframe=self.timeframe,
                        anchored_trend=signal_data.get("anchored_trend"),
                        emotion_index=signal_data.get("emotion_index"),
                        timing_indicator=signal_data.get("timing_indicator"),
                        signal_type=signal_data.get("signal_type"),
                        signal_strength=signal_data.get("signal_strength"),
                        filtered=signal_data.get("filtered"),
                        market_regime=signal_data.get("market_regime"),
                        current_price=signal_data.get("price"),
                        emotion_sign_changed=signal_data.get("emotion_sign_changed"),
                        trend_score=signal_data.get("trend_score"),
                        joint_trend=signal_data.get("joint_trend"),
                        ratio_trend=signal_data.get("ratio_trend"),
                    )
                    await self.recorder.record_signal(rec)
            except Exception:
                pass
            
            # 同时更新信号排行榜（按timing_indicator排序）
            await self._update_signal_leaderboard(symbol, signal_data, self.timeframe)
            
            # 检查是否是新信号并发送通知
            is_new_signal = self.check_signal_change(symbol, signal_data)
            if is_new_signal:
                # 更新历史记录
                self.last_signals[symbol] = signal_data

                # TET理论增强：先检查反向信号平仓
                # await self._check_counter_signal_exit(symbol, signal_data)

                # 测试交易模式：直接检查交易条件，不依赖通知条件
                if self.test_trading:
                    await self._check_and_execute_trade(symbol, signal_data)

                # 发送通知（仅满足阈值条件的信号）
                if self._meets_alert_criteria(signal_data):
                    logger.info(f"{symbol}: 新信号满足报警条件，发送通知")
                    self.send_notification(symbol, signal_data)

                    # 正常交易模式：检查是否需要开仓
                    if not self.test_trading:  # 避免重复检查
                        await self._check_and_execute_trade(symbol, signal_data)

            # 即使不是新信号，也要检查反向平仓（防止遗漏）
            else:
                # await self._check_counter_signal_exit(symbol, signal_data)
                pass
            
        except Exception as e:
            logger.error(f"{symbol}: 存储信号结果失败: {e}")
    
    async def _update_signal_leaderboard(self, symbol: str, signal_data: Dict, timeframe: str = None):
        """更新信号排行榜 - 支持多时间框架"""
        try:
            tf = timeframe or self.timeframe

            # 买入信号排行榜（timing_indicator > 1.0）
            if signal_data['timing_indicator'] > 1.0:
                await self.data_processor.redis_client.zadd(
                    f"tet:leaderboard:{tf}:buy",
                    {symbol: signal_data['timing_indicator']}
                )

            # 卖出信号排行榜（timing_indicator < -1.0）
            if signal_data['timing_indicator'] < -1.0:
                await self.data_processor.redis_client.zadd(
                    f"tet:leaderboard:{tf}:sell",
                    {symbol: abs(signal_data['timing_indicator'])}
                )

            # 全部信号列表（按绝对值排序）
            await self.data_processor.redis_client.zadd(
                f"tet:leaderboard:{tf}:all",
                {symbol: abs(signal_data['timing_indicator'])}
            )

            # 设置排行榜过期时间（1小时）
            await self.data_processor.redis_client.expire(f"tet:leaderboard:{tf}:buy", 3600)
            await self.data_processor.redis_client.expire(f"tet:leaderboard:{tf}:sell", 3600)
            await self.data_processor.redis_client.expire(f"tet:leaderboard:{tf}:all", 3600)

        except Exception as e:
            logger.error(f"更新排行榜失败: {e}")

    async def _check_and_execute_trade(self, symbol: str, signal_data: Dict):
        """TET理论增强的交易执行检查"""
        if not (self.enable_trading or self.test_trading) or not self.futures_trader:
            return

        if not self.futures_trader.trading_enabled:
            logger.warning(f"{symbol}: 合约交易器未启用，跳过开仓")
            return

        try:
            # TET理论开仓条件检查
            should_open, position_size_multiplier = await self._check_tet_entry_conditions(symbol, signal_data)

            if not should_open:
                return

            signal_type = signal_data.get('signal_type', '')
            timing_value = signal_data.get('timing_indicator', 0)
            market_regime = signal_data.get('market_regime', 'UNCERTAIN')

            # 测试交易模式
            if self.test_trading:
                if self.test_trade_executed:
                    return

                logger.info(f"🧪 [TET测试模式] {symbol}: 执行测试开仓")
                logger.info(f"   信号: {signal_type}, timing: {timing_value:.3f}")
                logger.info(f"   市场状态: {market_regime}, 仓位倍数: {position_size_multiplier:.2f}")

                # 执行测试开仓
                success = await self.futures_trader.handle_trading_signal(symbol, signal_data)

                if success:
                    logger.info(f"✅ [TET测试模式] {symbol}: 测试开仓成功")
                    self.test_trade_executed = True
                    logger.info("🎉 TET测试交易完成，程序将继续运行但不会再开仓")
                else:
                    logger.warning(f"⚠️ [TET测试模式] {symbol}: 测试开仓失败")
                return

            # 正常交易模式 - TET理论条件
            if self.enable_trading:
                logger.info(f"🚀 [TET] {symbol}: 满足TET开仓条件")
                logger.info(f"   信号: {signal_type}, timing: {timing_value:.3f}")
                logger.info(f"   市场状态: {market_regime}, 仓位倍数: {position_size_multiplier:.2f}")

                # 根据TET条件调整信号数据
                enhanced_signal_data = signal_data.copy()
                enhanced_signal_data['tet_position_multiplier'] = position_size_multiplier

                # 执行开仓
                success = await self.futures_trader.handle_trading_signal(symbol, enhanced_signal_data)

                if success:
                    logger.info(f"✅ [TET] {symbol}: 开仓成功")
                else:
                    logger.warning(f"⚠️ [TET] {symbol}: 开仓失败或跳过")

        except Exception as e:
            logger.error(f"{symbol}: TET交易检查异常: {e}")

    async def _check_tet_entry_conditions(self, symbol: str, signal_data: Dict) -> tuple:
        """
        TET理论开仓条件检查

        Returns:
            (should_open: bool, position_size_multiplier: float)
        """
        try:
            signal_type = signal_data.get('signal_type', 'HOLD')
            timing_value = signal_data.get('timing_indicator', 0)
            anchored_trend = signal_data.get('anchored_trend', 0)
            emotion_index = signal_data.get('emotion_index', 0)
            trend_score = signal_data.get('trend_score', 0)
            market_regime = signal_data.get('market_regime', 'UNCERTAIN')
            filtered = signal_data.get('filtered', False)
            emotion_sign_changed = signal_data.get('emotion_sign_changed', False)

            # 基础条件：必须是经过TET过滤的信号
            if not filtered:
                logger.debug(f"{symbol}: 信号未通过TET过滤")
                return False, 0.0

            # TET三重验证条件（买入为例）
            if signal_type in ['STRONG_BUY', 'BUY']:
                # 新增：回测式进场gating（仅在阈值上/下穿 + 锚定趋势强 + 低情绪或情绪转折）
                bar_index = signal_data.get('bar_index', None)
                crossed_buy_up = signal_data.get('crossed_buy_up', False)
                low_emotion_or_turn = (abs(emotion_index) < self.emotion_neutral_threshold) or emotion_sign_changed
                gating_ok = (
                    bool(crossed_buy_up) and
                    anchored_trend > self.trend_threshold and
                    low_emotion_or_turn
                )
                if not gating_ok:
                    logger.debug(f"{symbol}: 回测式gating未通过（多头）")
                    return False, 0.0
                # 冷却K线（多头方向）
                if isinstance(bar_index, int):
                    last_idx = self.last_long_entry_bar_index.get(symbol)
                    if last_idx is not None and (bar_index - last_idx) < self.cooldown_bars:
                        logger.debug(f"{symbol}: 多头冷却中 {bar_index - last_idx}/{self.cooldown_bars}")
                        return False, 0.0
                    self.last_long_entry_bar_index[symbol] = bar_index
                # 1. 锚定趋势强度检查
                if anchored_trend < self.tet_long_trend_threshold:
                    logger.debug(f"{symbol}: 锚定趋势不够强 ({anchored_trend:.3f} < {self.tet_long_trend_threshold})")
                    return False, 0.0

                # 2. 情绪状态检查 - 必须超卖
                if emotion_index > -self.tet_oversold_threshold:
                    logger.debug(f"{symbol}: 情绪未超卖 ({emotion_index:.3f} > -{self.tet_oversold_threshold})")
                    return False, 0.0

                # 3. 原始趋势确认
                if trend_score < 0.3:
                    logger.debug(f"{symbol}: 原始趋势确认不足 ({trend_score:.3f} < 0.3)")
                    return False, 0.0

                # 4. 市场状态检查
                if market_regime in ['BEAR', 'RANGING']:
                    logger.debug(f"{symbol}: 市场状态不适合开仓 ({market_regime})")
                    return False, 0.0

                # 5. Timing强度要求
                min_timing = 1.0  # 基础要求
                if self.test_trading:
                    min_timing = 0.8  # 测试模式降低要求

                if timing_value < min_timing:
                    logger.debug(f"{symbol}: Timing强度不足 ({timing_value:.3f} < {min_timing})")
                    return False, 0.0

                # 计算仓位倍数（基于TET理论）
                position_multiplier = self._calculate_tet_position_size(
                    anchored_trend, emotion_index, trend_score, timing_value,
                    market_regime, emotion_sign_changed
                )

                logger.debug(f"{symbol}: TET开仓条件满足 - "
                           f"锚定:{anchored_trend:.3f}, 情绪:{emotion_index:.3f}, "
                           f"趋势:{trend_score:.3f}, timing:{timing_value:.3f}, "
                           f"状态:{market_regime}, 仓位倍数:{position_multiplier:.2f}")

                return True, position_multiplier

            # 卖出条件（镜像逻辑）
            elif signal_type in ['STRONG_SELL', 'SELL']:
                # 新增：回测式进场gating（仅在阈值上/下穿 + 锚定趋势强 + 低情绪或情绪转折）
                bar_index = signal_data.get('bar_index', None)
                crossed_sell_down = signal_data.get('crossed_sell_down', False)
                low_emotion_or_turn = (abs(emotion_index) < self.emotion_neutral_threshold) or emotion_sign_changed
                gating_ok = (
                    bool(crossed_sell_down) and
                    anchored_trend < -self.trend_threshold and
                    low_emotion_or_turn
                )
                if not gating_ok:
                    logger.debug(f"{symbol}: 回测式gating未通过（空头）")
                    return False, 0.0
                # 冷却K线（空头方向）
                if isinstance(bar_index, int):
                    last_idx = self.last_short_entry_bar_index.get(symbol)
                    if last_idx is not None and (bar_index - last_idx) < self.cooldown_bars:
                        logger.debug(f"{symbol}: 空头冷却中 {bar_index - last_idx}/{self.cooldown_bars}")
                        return False, 0.0
                    self.last_short_entry_bar_index[symbol] = bar_index

                if (anchored_trend < -self.tet_short_trend_threshold and
                    emotion_index > self.tet_overbought_threshold and
                    trend_score < -0.3 and
                    market_regime not in ['BULL'] and
                    timing_value < -1.0):

                    position_multiplier = self._calculate_tet_position_size(
                        anchored_trend, emotion_index, trend_score, timing_value,
                        market_regime, emotion_sign_changed
                    )
                    return True, position_multiplier

            return False, 0.0

        except Exception as e:
            logger.error(f"{symbol}: TET开仓条件检查失败: {e}")
            return False, 0.0

    def _calculate_tet_position_size(self, anchored_trend: float, emotion_index: float,
                                   trend_score: float, timing_value: float,
                                   market_regime: str, emotion_sign_changed: bool) -> float:
        """基于TET理论计算仓位倍数"""
        base_multiplier = 1.0

        # 1. 趋势强度加权 (论文提到higher trend = stronger position)
        trend_strength = abs(anchored_trend)
        if trend_strength > 0.7:
            base_multiplier *= 1.5
        elif trend_strength > 0.5:
            base_multiplier *= 1.2

        # 2. 情绪极端程度加权
        emotion_strength = abs(emotion_index)
        if emotion_strength > 0.7:
            base_multiplier *= 1.3
        elif emotion_strength > 0.5:
            base_multiplier *= 1.1

        # 3. 市场状态加权
        if market_regime == 'BULL':
            base_multiplier *= 1.2
        elif market_regime == 'TRANSITION':
            base_multiplier *= 0.8

        # 4. 情绪转折时机加权（TET核心）
        if emotion_sign_changed:
            base_multiplier *= 1.3

        # 5. Timing强度加权
        timing_strength = abs(timing_value)
        if timing_strength > 2.0:
            base_multiplier *= 1.4
        elif timing_strength > 1.5:
            base_multiplier *= 1.2

        # 限制在合理范围内
        return min(max(base_multiplier, 0.5), 2.0)

    async def _check_counter_signal_exit(self, symbol: str, signal_data: Dict):
        """TET理论反向信号平仓检查"""
        if not (self.enable_trading or self.test_trading) or not self.futures_trader:
            return

        try:
            # 获取当前持仓
            if not hasattr(self.futures_trader, 'active_positions') or symbol not in self.futures_trader.active_positions:
                return

            position = self.futures_trader.active_positions[symbol]
            position_side = position.get('side', '')

            if not position_side:
                return

            anchored_trend = signal_data.get('anchored_trend', 0)
            emotion_index = signal_data.get('emotion_index', 0)
            timing_value = signal_data.get('timing_indicator', 0)
            market_regime = signal_data.get('market_regime', 'UNCERTAIN')

            should_close = False
            close_reason = ""

            # TET理论反向信号检查
            if position_side == 'long':
                # 多头平仓条件（TET理论）
                if emotion_index > self.tet_overbought_threshold:  # 情绪转为超买
                    should_close = True
                    close_reason = "TET反向信号: 情绪超买"
                elif anchored_trend < 0:  # 锚定趋势转负
                    should_close = True
                    close_reason = "TET反向信号: 锚定趋势转负"
                elif timing_value < -0.5:  # 强卖出信号
                    should_close = True
                    close_reason = "TET反向信号: 强卖出时机"
                elif market_regime == 'BEAR':  # 市场转熊
                    should_close = True
                    close_reason = "TET反向信号: 市场转熊"

            elif position_side == 'short':
                # 空头平仓条件（镜像逻辑）
                if emotion_index < -self.tet_oversold_threshold:  # 情绪转为超卖
                    should_close = True
                    close_reason = "TET反向信号: 情绪超卖"
                elif anchored_trend > 0:  # 锚定趋势转正
                    should_close = True
                    close_reason = "TET反向信号: 锚定趋势转正"
                elif timing_value > 0.5:  # 强买入信号
                    should_close = True
                    close_reason = "TET反向信号: 强买入时机"
                elif market_regime == 'BULL':  # 市场转牛
                    should_close = True
                    close_reason = "TET反向信号: 市场转牛"

            if should_close:
                logger.info(f"🔄 [TET反向平仓] {symbol}: {close_reason}")
                logger.info(f"   锚定趋势: {anchored_trend:.3f}, 情绪: {emotion_index:.3f}")
                logger.info(f"   时机指标: {timing_value:.3f}, 市场状态: {market_regime}")

                # 执行平仓
                success = await self.futures_trader.close_position(symbol, close_reason)

                if success:
                    logger.info(f"✅ [TET反向平仓] {symbol}: 平仓成功")
                else:
                    logger.warning(f"⚠️ [TET反向平仓] {symbol}: 平仓失败")

        except Exception as e:
            logger.error(f"{symbol}: TET反向信号检查失败: {e}")

    def _calculate_regime_statistics(self, signals: List[Dict]) -> Dict:
        """计算市场状态统计信息"""
        if not self.use_tet_logic or not signals:
            return {}

        regime_counts = {'BULL': 0, 'BEAR': 0, 'RANGING': 0, 'TRANSITION': 0, 'UNCERTAIN': 0}
        signal_types = {'STRONG_BUY': 0, 'BUY': 0, 'HOLD': 0, 'SELL': 0, 'STRONG_SELL': 0}
        filtered_signals = 0
        emotion_changes = 0

        for signal in signals:
            regime = signal.get('market_regime', 'UNCERTAIN')
            signal_type = signal.get('signal_type', 'HOLD')
            filtered = signal.get('filtered', False)
            emotion_changed = signal.get('emotion_sign_changed', False)

            if regime in regime_counts:
                regime_counts[regime] += 1

            if signal_type in signal_types:
                signal_types[signal_type] += 1

            if filtered:
                filtered_signals += 1

            if emotion_changed:
                emotion_changes += 1

        total_signals = len(signals)
        return {
            "regime_distribution": regime_counts,
            "signal_distribution": signal_types,
            "filtered_rate": filtered_signals / total_signals if total_signals > 0 else 0,
            "emotion_change_rate": emotion_changes / total_signals if total_signals > 0 else 0,
            "market_health": self._assess_market_health(regime_counts, total_signals)
        }

    def _assess_market_health(self, regime_counts: Dict, total_signals: int) -> str:
        """评估市场健康状况"""
        if total_signals == 0:
            return "INSUFFICIENT_DATA"

        bull_pct = regime_counts.get('BULL', 0) / total_signals
        bear_pct = regime_counts.get('BEAR', 0) / total_signals
        ranging_pct = regime_counts.get('RANGING', 0) / total_signals

        if bull_pct > 0.5:
            return "HEALTHY_BULL"
        elif bear_pct > 0.5:
            return "BEARISH"
        elif ranging_pct > 0.5:
            return "SIDEWAYS"
        elif bull_pct > 0.3 and bear_pct < 0.3:
            return "MODERATELY_BULLISH"
        elif bear_pct > 0.3 and bull_pct < 0.3:
            return "MODERATELY_BEARISH"
        else:
            return "MIXED_SIGNALS"

    
    async def batch_calculate_signals(self, symbol_batch: List[str]) -> List[Optional[Dict]]:
        """批量计算信号 - 并发优化"""
        async with self.semaphore:
            tasks = []
            for symbol in symbol_batch:
                task = self.calculate_signal_for_symbol(symbol)
                tasks.append(task)
            
            # 并发计算整个批次
            results = await asyncio.gather(*tasks, return_exceptions=True)
            return results
    
    async def scan_all_symbols(self) -> Dict:
        """扫描所有交易对并计算信号 - 并发批量优化"""
        start_time = time.time()
        logger.info(f"开始并发批量扫描{len(self.symbols)}个交易对...")
        logger.info(f"批次大小: {self.batch_size}, 最大并发批次: {self.max_concurrent_batches}")
        
        # 将符号分批
        symbol_batches = [
            self.symbols[i:i + self.batch_size] 
            for i in range(0, len(self.symbols), self.batch_size)
        ]
        
        logger.info(f"分为 {len(symbol_batches)} 个批次并发处理")
        
        # 并发处理所有批次
        batch_tasks = [self.batch_calculate_signals(batch) for batch in symbol_batches]
        batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
        
        # 展开批次结果
        results = []
        for batch_result in batch_results:
            if isinstance(batch_result, Exception):
                logger.error(f"批次处理异常: {batch_result}")
                results.extend([None] * self.batch_size)
            else:
                results.extend(batch_result)
        
        # 处理结果
        successful_signals = []
        failed_count = 0
        
        for i, result in enumerate(results):
            if i >= len(self.symbols):  # 防止索引越界
                break
                
            symbol = self.symbols[i]
            
            if isinstance(result, Exception):
                logger.error(f"{symbol}: 计算异常: {result}")
                failed_count += 1
            elif result is None:
                failed_count += 1
            else:
                successful_signals.append(result)
                # 存储信号结果
                await self.store_signal_result(symbol, result)
        
        elapsed_time = time.time() - start_time
        
        # TET理论增强：统计市场状态分布
        regime_stats = self._calculate_regime_statistics(successful_signals)

        # 更新当前转折率以供下次扫描使用
        if regime_stats:
            self.current_emotion_change_rate = regime_stats.get('emotion_change_rate', 0)

        # 异步存储市场状态和情绪统计数据到Redis（不阻塞主流程）
        if self.use_tet_logic:
            asyncio.create_task(self._store_market_regime_statistics(regime_stats))
            asyncio.create_task(self._store_emotion_statistics(successful_signals))
            # 计算并存储全局情绪转折率
            asyncio.create_task(self._calculate_global_emotion_turn_rate(successful_signals))

        scan_summary = {
            "scan_time": elapsed_time,
            "total_symbols": len(self.symbols),
            "successful_count": len(successful_signals),
            "failed_count": failed_count,
            "signals": successful_signals,
            "timestamp": datetime.now().isoformat(),
            "tet_mode": self.use_tet_logic,
            "regime_statistics": regime_stats
        }
        
        # 使用Recorder记录扫描摘要到Redis历史（最小侵入）
        try:
            if self.recorder is not None:
                from core.signal_recorder import ScanRecord
                sr = ScanRecord(
                    timestamp=scan_summary["timestamp"],
                    timeframe=self.timeframe,
                    successful_count=scan_summary["successful_count"],
                    total_symbols=scan_summary["total_symbols"],
                    tet_mode=bool(self.use_tet_logic),
                    market_regime_stats=regime_stats or {},
                )
                await self.recorder.record_scan_summary(sr)
        except Exception:
            pass
        
        # TET理论增强日志
        if self.use_tet_logic and regime_stats:
            market_health = regime_stats.get('market_health', 'UNKNOWN')
            filtered_rate = regime_stats.get('filtered_rate', 0) * 100
            emotion_change_rate = regime_stats.get('emotion_change_rate', 0) * 100

            logger.info(f"扫描完成: {len(successful_signals)}/{len(self.symbols)} 成功, "
                       f"耗时 {elapsed_time:.1f}秒")
            logger.info(f"TET状态: 市场健康度={market_health}, 过滤率={filtered_rate:.1f}%, "
                       f"情绪转折率={emotion_change_rate:.1f}%")

            # 显示市场状态分布
            regime_dist = regime_stats.get('regime_distribution', {})
            if any(regime_dist.values()):
                regime_summary = ", ".join([f"{k}:{v}" for k, v in regime_dist.items() if v > 0])
                logger.info(f"市场分布: {regime_summary}")
        else:
            logger.info(f"扫描完成: {len(successful_signals)}/{len(self.symbols)} 成功, "
                       f"耗时 {elapsed_time:.1f}秒")

        return scan_summary
    
    async def run_continuous(self):
        """持续运行扫描服务"""
        self.is_running = True
        logger.info(f"快速扫描服务启动，扫描间隔: {self.scan_interval}秒")
        
        while self.is_running:
            try:
                scan_result = await self.scan_all_symbols()
                
                # 输出简要统计
                logger.info(f"本次扫描: {scan_result['successful_count']}成功, "
                           f"{scan_result['failed_count']}失败, "
                           f"耗时{scan_result['scan_time']:.1f}秒")
                
                # 等待下次扫描
                if self.is_running:
                    await asyncio.sleep(self.scan_interval)
                    
            except KeyboardInterrupt:
                logger.info("收到停止信号，正在关闭...")
                self.is_running = False
                break
            except Exception as e:
                logger.error(f"扫描循环出错: {e}")
                await asyncio.sleep(30)
        
        logger.info("快速扫描服务已停止")
    
    async def run_single_scan(self) -> Dict:
        """执行单次扫描（用于测试和手动触发）"""
        logger.info("执行单次快速扫描...")
        return await self.scan_all_symbols()
    
    def stop(self):
        """停止服务"""
        self.is_running = False

async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='TET快速扫描服务 - 基于Trend-Emotion-Timing理论',
        epilog='''
使用示例:
  # TET理论模式(默认) - 多空不对称
  python fast_scanner.py --test-trading

  # 调整TET阈值 - 分别设置多空参数
  python fast_scanner.py --tet-long-trend 0.6 --tet-short-trend 0.3 --tet-oversold 0.4

  # 禁用TET，回退原始逻辑
  python fast_scanner.py --disable-tet
        ''',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--once', action='store_true', help='只执行一次扫描后退出')
    parser.add_argument('--interval', type=int, default=60, help='扫描间隔（秒）')
    parser.add_argument('--timeframe', type=str, default='15m', help='时间框架 (15m, 30m, 1h, 2h, 4h, 1d)')
    # 添加通知参数
    parser.add_argument('--dingtalk-webhook', type=str, help='钉钉机器人Webhook URL', default='https://oapi.dingtalk.com/robot/send?access_token=68013d418c0cc183e180208be28f45746f88f41844f6b84fd1e558c1d95b665f')
    parser.add_argument('--dingtalk-secret', type=str, help='钉钉机器人Secret密钥', default='SEC94bb15b69f4c9a45f2d57fa639d46d5eedd77cb6f7b7faa3790c712a7ad666de')
    parser.add_argument('--telegram-token', type=str, help='Telegram机器人Token', default="8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M")
    parser.add_argument('--telegram-chat-id', type=str, help='Telegram聊天ID') #"-4820667365" , default="-1003072170844"
    # 交易参数
    parser.add_argument('--enable-trading', action='store_true', help='启用合约交易功能')
    parser.add_argument('--test-trading', action='store_true', help='启用测试交易模式（只开仓一次）')
    parser.add_argument('--api-key', type=str, help='币安API密钥')
    parser.add_argument('--api-secret', type=str, help='币安API密文')

    # 风控参数
    parser.add_argument('--max-positions', type=int, default=10, help='最大同时持仓数量 (默认: 5)')
    parser.add_argument('--stop-loss', type=float, default=3.0, help='止损百分比 (默认: 3.0%)')
    parser.add_argument('--take-profit', type=float, default=8.0, help='止盈百分比 (默认: 8.0%)')

    # 马丁格尔参数
    parser.add_argument('--enable-martingale', action='store_true', help='启用马丁格尔策略')
    parser.add_argument('--martingale-levels', type=int, default=3, help='马丁最大层数 (默认: 3, 总共4次开仓)')
    parser.add_argument('--martingale-multiplier', type=float, default=2.0, help='马丁递增倍率 (默认: 2.0)')

    # TET理论参数（考虑多空不对称性）
    parser.add_argument('--disable-tet', action='store_true', help='禁用TET理论，回退到原始逻辑')
    parser.add_argument('--tet-long-trend', type=float, default=0.5, help='多头锚定趋势阈值 (默认: 0.5)')
    parser.add_argument('--tet-short-trend', type=float, default=0.4, help='空头锚定趋势阈值 (默认: 0.4，空头更敏感)')
    parser.add_argument('--tet-oversold', type=float, default=0.5, help='超卖阈值，emotion < -threshold时买入 (默认: 0.5)')
    parser.add_argument('--tet-overbought', type=float, default=0.5, help='超买阈值，emotion > threshold时卖出 (默认: 0.5)')

    # 增强指标参数
    parser.add_argument('--enable-enhanced-indicators', action='store_true', help='启用增强指标')
    
    args = parser.parse_args()

    # 尝试从配置文件加载API密钥
    api_key = args.api_key
    api_secret = args.api_secret
    if not api_key or not api_secret:
        try:
            from core.config import BN_API_KEY, BN_API_SECRET
            api_key = api_key or BN_API_KEY
            api_secret = api_secret or BN_API_SECRET
            logger.info("✅ 从config.py加载API密钥")
        except ImportError:
            if args.enable_trading or args.test_trading:
                logger.error("❌ 启用交易但未提供API密钥，请使用 --api-key 和 --api-secret 参数")
                return

    # TET模式配置
    use_tet_logic = not args.disable_tet
    tet_mode_desc = "TET理论模式" if use_tet_logic else "原始逻辑模式"

    logger.info(f"启动TET快速扫描服务 - {tet_mode_desc}...")
    if args.test_trading:
        logger.info("🧪 测试交易模式已启用 - 将执行一次测试开仓")
        if use_tet_logic:
            logger.info("   使用TET理论三重验证（降低阈值）")
    elif args.enable_trading:
        logger.info("🚀 合约交易功能已启用 - 20x杠杆，100U仓位")
        if use_tet_logic:
            logger.info("   使用TET理论严格开仓条件")

    # 如果启用了交易，显示风控参数
    if args.enable_trading or args.test_trading:
        logger.info(f"📊 风控配置: 最大持仓{args.max_positions}个, 止损{args.stop_loss}%, 止盈{args.take_profit}%")
        if args.enable_martingale:
            logger.info(f"🔄 马丁配置: 启用马丁格尔策略, 最大{args.martingale_levels}层, 倍率{args.martingale_multiplier}x")

    # 转换风控参数为小数形式
    stop_loss_pct = args.stop_loss / 100.0 if args.stop_loss else None
    take_profit_pct = args.take_profit / 100.0 if args.take_profit else None

    async with FastScanner(
        dingtalk_webhook=args.dingtalk_webhook,
        dingtalk_secret=args.dingtalk_secret,
        telegram_bot_token=args.telegram_token,
        telegram_chat_id=args.telegram_chat_id,
        enable_trading=args.enable_trading,
        api_key=api_key,
        api_secret=api_secret,
        test_trading=args.test_trading,
        max_positions=args.max_positions,
        stop_loss_pct=stop_loss_pct,
        take_profit_pct=take_profit_pct,
        timeframe=args.timeframe,
        enable_martingale=args.enable_martingale,
        martingale_max_levels=args.martingale_levels,
        martingale_multiplier=args.martingale_multiplier,
        enable_enhanced_indicators=args.enable_enhanced_indicators
    ) as scanner:
        # 配置TET理论参数
        scanner.use_tet_logic = use_tet_logic
        if use_tet_logic:
            scanner.tet_long_trend_threshold = args.tet_long_trend
            scanner.tet_short_trend_threshold = args.tet_short_trend
            scanner.tet_oversold_threshold = args.tet_oversold
            scanner.tet_overbought_threshold = args.tet_overbought
            logger.info(f"🎯 TET理论配置（多空不对称）:")
            logger.info(f"   多头趋势阈值: {args.tet_long_trend}, 空头趋势阈值: {args.tet_short_trend}")
            logger.info(f"   超卖阈值: {args.tet_oversold}, 超买阈值: {args.tet_overbought}")
            logger.info(f"   时间框架层级: 主={args.timeframe}, 确认={scanner.confirm_timeframe}, 背景={scanner.background_timeframe}")
        else:
            logger.info("⚠️ 使用原始逻辑模式")

        if args.interval != 60:
            scanner.scan_interval = args.interval
            
        try:
            if args.once:
                # 单次扫描模式
                result = await scanner.run_single_scan()
                print(f"\n扫描完成:")
                print(f"成功: {result['successful_count']}/{result['total_symbols']}")
                print(f"耗时: {result['scan_time']:.1f}秒")
            else:
                # 持续扫描模式
                await scanner.run_continuous()
                
        except KeyboardInterrupt:
            logger.info("用户中断，正在优雅关闭...")

if __name__ == "__main__":
    asyncio.run(main())
