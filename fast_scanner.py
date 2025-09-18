"""
Fast Scanner for TET Framework
快速扫描服务 - 并发从Redis缓存读取数据，高性能信号计算，10-15秒完成扫描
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

# 添加src路径以导入现有模块
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from technical_indicators import TechnicalIndicators  # 直接使用原始组件
from anchoring_mechanism import AnchoringMechanism   # 直接使用原始组件
from futures_trader import FuturesTrader  # 添加合约交易器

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
             martingale_max_levels: int = 3, martingale_multiplier: float = 2.0):
        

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

        # 时间框架配置
        self.timeframe = timeframe

        # 合约交易功能
        self.enable_trading = enable_trading
        self.test_trading = test_trading
        self.test_trade_executed = False  # 测试交易执行标志
        self.futures_trader = None

        # 交易风控参数 (如果未提供则使用默认值)
        self.max_positions = max_positions if max_positions is not None else 5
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
        
        # 使用与real_time_signals.py完全相同的组件
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        
        self.scan_interval = 60
        self.is_running = False
        
        # 并发优化参数
        self.batch_size = 10
        self.max_concurrent_batches = 5
        self.semaphore = Semaphore(self.max_concurrent_batches)
        
        # 线程池用于CPU密集型计算
        self.thread_pool = ThreadPoolExecutor(max_workers=4)
        
        # 缓存预加载控制
        self.preload_cache = {}
        self.cache_ttl = 300
        
        # 信号阈值 - 与real_time_signals.py完全一致
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0
        
        # 从配置文件导入交易对列表
        try:
            from config import DEFAULT_SYMBOLS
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
    

    def _meets_alert_criteria(self, signal_data: Dict) -> bool:
        """检查信号是否满足报警条件"""
        timing_value = abs(signal_data.get('timing_indicator', 0))
        confidence = signal_data.get('confidence', 0)
        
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
        使用与real_time_signals.py完全一致的信号判断逻辑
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
    
    async def load_cached_data(self, symbol: str) -> Optional[Dict]:
        """从Redis加载缓存的K线数据"""
        try:
            redis_key = self._get_kline_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)
            
            if not cached_data:
                logger.warning(f"{symbol}: 未找到缓存数据")
                return None
            
            data_info = json.loads(cached_data)
            
            # 检查数据是否过期（超过5分钟）
            last_update = datetime.fromisoformat(data_info['last_update'])
            if datetime.now() - last_update > timedelta(minutes=5):
                age_minutes = (datetime.now() - last_update).total_seconds() / 60
                logger.warning(f"{symbol}: 缓存数据过期({age_minutes:.1f}分钟)")
                return None
            
            # 检查内存缓存
            cache_key = f"{symbol}_{data_info['last_update']}"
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
            logger.error(f"{symbol}: 加载缓存数据失败: {e}")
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
        """为单个交易对计算信号 - 使用原始逻辑"""
        try:
            # 加载缓存数据
            market_data = await self.load_cached_data(symbol)
            if not market_data:
                return None
            
            # 验证输入数据完整性
            if not market_data or 'close' not in market_data:
                logger.warning(f"{symbol}: 市场数据不完整")
                return None
            
            data_len = len(market_data['close'])
            if data_len < 50:
                logger.warning(f"{symbol}: 数据点不足({data_len}个)，需要至少50个")
                return None
            
            # 使用线程池运行CPU密集型计算
            loop = asyncio.get_event_loop()
            try:
                indicators = await loop.run_in_executor(
                    self.thread_pool,
                    self.calculate_indicators_original_logic,
                    market_data
                )
            except Exception as e:
                logger.error(f"{symbol}: 指标计算异常: {e}")
                return None
            
            if not indicators or len(indicators.get('timing_indicator', [])) == 0:
                logger.warning(f"{symbol}: 指标计算结果为空")
                return None
            
            # 提取最新信号
            latest_signal = self._extract_latest_signal(symbol, indicators, market_data)
            
            return latest_signal
            
        except Exception as e:
            logger.error(f"{symbol}: 信号计算失败: {e}")
            return None
    
    def _extract_latest_signal(self, symbol: str, indicators: Dict, market_data: Dict = None) -> Dict:
        """提取最新的信号信息"""
        try:
            # 获取最新的有效值
            timing_indicator = indicators['timing_indicator']
            anchored_trend = indicators['anchored_trend']
            emotion_index = indicators['emotion_index']
            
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
            
            # 使用原始逻辑获取信号解释
            signal_type = self._get_signal_type_original_logic(timing_value)
            
            # 计算置信度 - 与real_time_signals.py第383行完全一致
            confidence = min(abs(timing_value) / 2.0, 1.0) * 100
            
            # 生成解释 - 使用与原脚本相同的逻辑
            explanation = self.generate_explanation_original_logic(timing_value, anchored_value, emotion_value, signal_type)
            
            signal_result = {
                "symbol": symbol,
                "timing_indicator": timing_value,
                "anchored_trend": anchored_value,
                "emotion_index": emotion_value,
                "signal_type": signal_type,
                "signal_strength": abs(timing_value),
                "confidence": confidence,  # 添加置信度
                "explanation": explanation,  # 添加解释
                "price": latest_price,
                "calculated_at": datetime.now().isoformat(),
                "data_points": len(timing_indicator)
            }
            
            return signal_result
            
        except Exception as e:
            logger.error(f"{symbol}: 提取信号失败: {e}")
            return None
    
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
    
    async def store_signal_result(self, symbol: str, signal_data: Dict):
        """存储信号结果到Redis并检查是否需要发送通知"""
        try:
            redis_key = self._get_signal_redis_key(symbol)
            
            # 存储信号数据（1小时过期）
            await self.data_processor.redis_client.setex(
                redis_key, 3600, json.dumps(signal_data)
            )
            
            # 同时更新信号排行榜（按timing_indicator排序）
            await self._update_signal_leaderboard(symbol, signal_data, self.timeframe)
            
            # 检查是否是新信号并发送通知
            is_new_signal = self.check_signal_change(symbol, signal_data)
            if is_new_signal:
                # 更新历史记录
                self.last_signals[symbol] = signal_data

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
        """检查信号并执行交易"""
        if not (self.enable_trading or self.test_trading) or not self.futures_trader:
            return

        if not self.futures_trader.trading_enabled:
            logger.warning(f"{symbol}: 合约交易器未启用，跳过开仓")
            return

        try:
            signal_type = signal_data.get('signal_type', '')
            timing_value = signal_data.get('timing_indicator', 0)
            price = signal_data.get('price', 0)

            # 测试交易模式：只执行一次，选择第一个符合条件的标的
            if self.test_trading:
                if self.test_trade_executed:
                    return  # 已经执行过测试交易，跳过

                # 测试模式：大幅降低开仓条件便于测试，只需要有任何买入信号即可
                if signal_type in ['BUY', 'STRONG_BUY'] and timing_value > 1.1:
                    logger.info(f"🧪 [测试模式] {symbol}: 执行测试开仓 - {signal_type}, timing: {timing_value:.3f}")

                    # 执行测试开仓
                    success = await self.futures_trader.handle_trading_signal(symbol, signal_data)

                    if success:
                        logger.info(f"✅ [测试模式] {symbol}: 测试开仓成功")
                        self.test_trade_executed = True  # 标记已执行
                        logger.info("🎉 测试交易完成，程序将继续运行但不会再开仓")
                    else:
                        logger.warning(f"⚠️ [测试模式] {symbol}: 测试开仓失败")
                    return
                else:
                    logger.debug(f"🧪 [测试模式] {symbol}: 不满足测试条件 - {signal_type}, timing: {timing_value:.3f} (需要BUY/STRONG_BUY + timing > 0.5)")

            # 正常交易模式
            if self.enable_trading:
                # 正常开仓条件：STRONG_BUY信号，且timing_value > 1.53
                if signal_type in ['STRONG_BUY', "STRONG_SELL"] and timing_value > 1.53:
                    logger.info(f"🚀 {symbol}: 满足开仓条件 - {signal_type}, timing: {timing_value:.3f}")

                    # 执行开仓
                    success = await self.futures_trader.handle_trading_signal(symbol, signal_data)

                    if success:
                        logger.info(f"✅ {symbol}: 开仓成功")
                    else:
                        logger.warning(f"⚠️ {symbol}: 开仓失败或跳过")
                else:
                    logger.debug(f"{symbol}: 不满足开仓条件 - {signal_type}, timing: {timing_value:.3f}")

        except Exception as e:
            logger.error(f"{symbol}: 检查开仓异常: {e}")

    async def preload_benchmark_data(self):
        """预加载基准数据并缓存"""
        if self.benchmark_symbol in self.symbols:
            self.benchmark_data_cache = await self.load_cached_data(self.benchmark_symbol)
            if self.benchmark_data_cache:
                logger.info(f"基准数据 {self.benchmark_symbol} 预加载成功")
            else:
                logger.warning(f"基准数据 {self.benchmark_symbol} 加载失败")
    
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
        
        scan_summary = {
            "scan_time": elapsed_time,
            "total_symbols": len(self.symbols),
            "successful_count": len(successful_signals),
            "failed_count": failed_count,
            "signals": successful_signals,
            "timestamp": datetime.now().isoformat()
        }
        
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
    
    parser = argparse.ArgumentParser(description='TET快速扫描服务 - 原始逻辑版')
    parser.add_argument('--once', action='store_true', help='只执行一次扫描后退出')
    parser.add_argument('--interval', type=int, default=60, help='扫描间隔（秒）')
    parser.add_argument('--timeframe', type=str, default='15m', help='时间框架 (15m, 30m, 1h, 2h, 4h, 1d)')
    # 添加通知参数
    parser.add_argument('--dingtalk-webhook', type=str, help='钉钉机器人Webhook URL', default='https://oapi.dingtalk.com/robot/send?access_token=68013d418c0cc183e180208be28f45746f88f41844f6b84fd1e558c1d95b665f')
    parser.add_argument('--dingtalk-secret', type=str, help='钉钉机器人Secret密钥', default='SEC94bb15b69f4c9a45f2d57fa639d46d5eedd77cb6f7b7faa3790c712a7ad666de')
    parser.add_argument('--telegram-token', type=str, help='Telegram机器人Token', default="8446210845:AAEy90JC5_XiGN5RzUVkKtVjir75xF1w57M")
    parser.add_argument('--telegram-chat-id', type=str, help='Telegram聊天ID', default="-1003072170844") #"-4820667365"

    # 交易参数
    parser.add_argument('--enable-trading', action='store_true', help='启用合约交易功能')
    parser.add_argument('--test-trading', action='store_true', help='启用测试交易模式（只开仓一次）')
    parser.add_argument('--api-key', type=str, help='币安API密钥')
    parser.add_argument('--api-secret', type=str, help='币安API密文')

    # 风控参数
    parser.add_argument('--max-positions', type=int, default=5, help='最大同时持仓数量 (默认: 5)')
    parser.add_argument('--stop-loss', type=float, default=3.0, help='止损百分比 (默认: 3.0%)')
    parser.add_argument('--take-profit', type=float, default=8.0, help='止盈百分比 (默认: 8.0%)')

    # 马丁格尔参数
    parser.add_argument('--enable-martingale', action='store_true', help='启用马丁格尔策略')
    parser.add_argument('--martingale-levels', type=int, default=3, help='马丁最大层数 (默认: 3, 总共4次开仓)')
    parser.add_argument('--martingale-multiplier', type=float, default=2.0, help='马丁递增倍率 (默认: 2.0)')
    
    args = parser.parse_args()

    # 尝试从配置文件加载API密钥
    api_key = args.api_key
    api_secret = args.api_secret
    if not api_key or not api_secret:
        try:
            from config import BN_API_KEY, BN_API_SECRET
            api_key = api_key or BN_API_KEY
            api_secret = api_secret or BN_API_SECRET
            logger.info("✅ 从config.py加载API密钥")
        except ImportError:
            if args.enable_trading or args.test_trading:
                logger.error("❌ 启用交易但未提供API密钥，请使用 --api-key 和 --api-secret 参数")
                return

    logger.info("启动TET快速扫描服务 - 使用原始real_time_signals.py逻辑...")
    if args.test_trading:
        logger.info("🧪 测试交易模式已启用 - 将执行一次测试开仓（降低条件）")
    elif args.enable_trading:
        logger.info("🚀 合约交易功能已启用 - 20x杠杆，100U仓位")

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
        martingale_multiplier=args.martingale_multiplier
    ) as scanner:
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