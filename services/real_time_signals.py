#!/usr/bin/env python3
"""
Real-Time Trading Signals Monitor
Provides live buy/sell signals based on Trend-Emotion-Timing Framework
"""

import asyncio
import sys
import os
import json
import logging
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd
import numpy as np
import colorama
from colorama import Fore, Back, Style
import pytz

# 设置Windows控制台编码为UTF-8
if sys.platform.startswith('win'):
    try:
        # Python 3.7+
        sys.stdout.reconfigure(encoding='utf-8', errors='ignore')
        sys.stderr.reconfigure(encoding='utf-8', errors='ignore')
    except AttributeError:
        # 旧版本Python的处理方式
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())

# Add project root and core to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'core'))

from core.data_processor import CryptoDataProcessor
from core.technical_indicators import TechnicalIndicators
from core.anchoring_mechanism import AnchoringMechanism

colorama.init()

logging.basicConfig(
    level=logging.INFO,  # 恢复INFO级别
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tet_signals.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# 减少ccxt和requests的日志输出
logging.getLogger('ccxt').setLevel(logging.WARNING)
logging.getLogger('urllib3').setLevel(logging.WARNING)
logging.getLogger('requests').setLevel(logging.WARNING)

# ======================= 钉钉告警类 =======================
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
                    # 移除emoji以避免编码问题
                    safe_title = title.encode('ascii', errors='ignore').decode('ascii')
                    logger.info(f"[DingTalk] Alert sent: {safe_title}")
                    
        except Exception as e:
            logger.error(f"[DingTalk] error: {e}")

# ======================= Telegram告警类 =======================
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
        
        # 使用纯文本格式，避免解析错误
        content = "\n".join(text_lines)
        
        # 彻底清理所有可能导致解析错误的字符
        content = content.replace("**", "").replace("*", "")
        content = content.replace("## ", "")
        content = content.replace("---", "━━━━━━━━━━")
        content = content.replace("`", "")  # 移除反引号
        content = content.replace("_", " ") # 替换下划线
        content = content.replace("[", "(").replace("]", ")")  # 替换方括号
        
        title_clean = title.replace("**", "").replace("*", "")
        title_clean = title_clean.replace("`", "").replace("_", " ")
        
        # 构建最终消息
        final_message = f"{title_clean}\n\n{content}"
        
        # 检查消息长度（Telegram限制4096字符）
        if len(final_message) > 4096:
            # 截断消息
            final_message = final_message[:4090] + "..."
            logger.warning(f"[Telegram] Message truncated due to length limit")
        
        # 调试：记录实际发送的消息内容
        logger.debug(f"[Telegram] Message length: {len(final_message)}")
        logger.debug(f"[Telegram] Message content: {repr(final_message[:200])}...")
        
        # 使用纯文本格式，确保没有parse_mode
        payload = {
            "chat_id": self.chat_id,
            "text": final_message,
            "disable_web_page_preview": True
            # 注意：没有parse_mode参数，确保是纯文本
        }
        
        try:
            # 添加重试机制和SSL配置
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            # 配置重试策略
            retry_strategy = Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["POST"]
            )
            
            session = requests.Session()
            adapter = HTTPAdapter(max_retries=retry_strategy)
            session.mount("https://", adapter)
            
            # 多种连接配置尝试
            configs = [
                {"verify": True, "timeout": 15},  # 正常SSL
                {"verify": False, "timeout": 15}, # 禁用SSL验证
                {"verify": True, "timeout": 30},  # 延长超时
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
                # 如果是400错误，记录payload以便调试
                if resp.status_code == 400:
                    logger.debug(f"[Telegram] Failed payload: {payload}")
            else:
                response_data = resp.json()
                if not response_data.get("ok"):
                    logger.error(f"[Telegram] API Error: {response_data}")
                    # 记录失败的payload
                    logger.debug(f"[Telegram] Failed payload: {payload}")
                else:
                    # 移除emoji以避免编码问题
                    safe_title = title.encode('ascii', errors='ignore').decode('ascii')
                    logger.info(f"[Telegram] Alert sent: {safe_title}")
                    
        except Exception as e:
            logger.error(f"[Telegram] error: {e}")
            # Fallback: 至少记录信号到日志
            safe_title = title.encode('ascii', errors='ignore').decode('ascii')
            logger.warning(f"[Telegram] Failed to send alert, logged locally: {safe_title}")
            
            # 如果是SSL错误，给出提示
            if "SSL" in str(e) or "ssl" in str(e).lower():
                logger.info("[Telegram] SSL错误可能需要代理或网络配置调整")

class RealTimeSignalMonitor:
    """Real-time trading signals monitor"""
    
    def __init__(self, symbols: List[str], timeframe: str = '15m', lookback_days: int = 30,
                 dingtalk_webhook: str = None, dingtalk_secret: str = None,
                 telegram_bot_token: str = None, telegram_chat_id: str = None):
        """
        Initialize the real-time monitor
        
        Args:
            symbols: List of symbols to monitor
            timeframe: Data timeframe for analysis
            lookback_days: Days of historical data for calculation
            dingtalk_webhook: 钉钉机器人Webhook URL
            dingtalk_secret: 钉钉机器人Secret密钥
            telegram_bot_token: Telegram机器人Token
            telegram_chat_id: Telegram聊天ID
        """
        self.symbols = symbols
        self.timeframe = timeframe
        self.lookback_days = lookback_days
        
        self.ti = TechnicalIndicators(enable_enhanced_indicators=True)
        self.am = AnchoringMechanism()

        # Signal storage
        self.signal_history = {}
        self.last_signals = {}

        # Redis client for leaderboard (will be initialized when needed)
        self.redis_client = None
        
        # Alert thresholds (基于实盘经验)
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0
        
        # 实际报警阈值 (更严格的标准)
        self.alert_timing_threshold = 1.5     # timing指标阈值
        self.alert_confidence_threshold = 75  # 置信度阈值
        
        # Initialize DingTalk alerter
        self.dingtalk = None
        if dingtalk_webhook:
            self.dingtalk = DingTalk(dingtalk_webhook, dingtalk_secret)
            logger.info("DingTalk alerts enabled")
        
        # Initialize Telegram alerter
        self.telegram = None
        if telegram_bot_token and telegram_chat_id:
            self.telegram = Telegram(telegram_bot_token, telegram_chat_id)
            logger.info("Telegram alerts enabled")
        
        # Scan interval (can be overridden) - 增加间隔减少API压力
        self.scan_interval = 60
        
        logger.info(f"Initialized monitor for {len(symbols)} symbols with {timeframe} timeframe")
    
    async def get_latest_indicators(self, symbol: str) -> Optional[Dict]:
        """Get latest indicators for a symbol"""
        
        processor = None
        try:
            processor = CryptoDataProcessor()
            await processor.initialize()
            
            # Fetch recent data with caching
            data = await self._fetch_cached_data(processor, symbol, self.lookback_days, self.timeframe)
            
            if data.empty or len(data) < 50:
                logger.warning(f"Insufficient data for {symbol}")
                return None
            
            processed_data = processor.process_market_data(data)
            
            # Calculate indicators
            prices = processed_data['close']
            high = processed_data['high']
            low = processed_data['low']
            
            trend_score = self.ti.calculate_trend_score(prices)
            emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            
            # Get latest values (non-NaN)
            latest_idx = len(prices) - 1
            while latest_idx >= 0 and (
                np.isnan(timing_indicator[latest_idx]) or 
                np.isnan(anchored_trend[latest_idx]) or 
                np.isnan(emotion_index[latest_idx])
            ):
                latest_idx -= 1
            
            if latest_idx < 0:
                logger.warning(f"No valid indicators for {symbol}")
                return None
            
            return {
                'symbol': symbol,
                'timestamp': data.index[latest_idx],
                'price': prices[latest_idx],
                'trend_score': trend_score[latest_idx],
                'emotion_index': emotion_index[latest_idx],
                'anchored_trend': anchored_trend[latest_idx],
                'timing_indicator': timing_indicator[latest_idx],
                'data_points': len(data)
            }
            
        except Exception as e:
            logger.error(f"Error getting indicators for {symbol}: {e}")
            return None
        finally:
            # Ensure proper cleanup
            if processor:
                try:
                    await processor.cleanup()
                except Exception as cleanup_error:
                    logger.warning(f"Error during cleanup for {symbol}: {cleanup_error}")
    
    def analyze_signal(self, indicators: Dict) -> Dict:
        """Analyze indicators and generate trading signal"""
        
        timing = indicators['timing_indicator']
        trend = indicators['anchored_trend']
        emotion = indicators['emotion_index']
        price = indicators['price']
        
        # Determine signal type
        if timing > self.strong_buy_threshold:
            if timing > 1.6:
                signal_type = 'STRONG_BUY'
                color = Fore.GREEN + Back.BLACK
                urgency = 'HIGH'
            else:
                signal_type = 'BUY'
                color = Fore.LIGHTGREEN_EX
                urgency = 'MEDIUM'
        elif timing < self.strong_sell_threshold:
            if timing < -1.6:
                signal_type = 'STRONG_SELL'
                color = Fore.RED + Back.BLACK
                urgency = 'HIGH'
            else:
                signal_type = 'SELL'
                color = Fore.LIGHTRED_EX
                urgency = 'MEDIUM'
        else:
            signal_type = 'HOLD'
            color = Fore.YELLOW
            urgency = 'LOW'
        
        # Calculate confidence based on signal strength
        confidence = min(abs(timing) / 2.0, 1.0) * 100
        
        # Generate explanation
        explanation = self.generate_explanation(timing, trend, emotion, signal_type)
        
        return {
            'signal_type': signal_type,
            'timing_value': timing,
            'trend_value': trend,
            'emotion_value': emotion,
            'confidence': confidence,
            'urgency': urgency,
            'color': color,
            'explanation': explanation,
            'price': price,
            'timestamp': indicators['timestamp']
        }
    
    def generate_explanation(self, timing: float, trend: float, emotion: float, signal_type: str) -> str:
        """Generate human-readable explanation of the signal"""
        
        trend_desc = "uptrend" if trend > 0.3 else "downtrend" if trend < -0.3 else "sideways"
        emotion_desc = "overbought" if emotion > 0.3 else "oversold" if emotion < -0.3 else "neutral"
        
        if signal_type in ['STRONG_BUY', 'BUY']:
            return f"买入信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        elif signal_type in ['STRONG_SELL', 'SELL']:
            return f"卖出信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        else:
            return f"持有: 时机指标{timing:.3f}，信号不够强"
    
    def check_signal_change(self, symbol: str, new_signal: Dict) -> bool:
        """Check if signal has changed from last check"""
        
        if symbol not in self.last_signals:
            return True
        
        last_signal = self.last_signals[symbol]
        
        # Check for signal type change
        if new_signal['signal_type'] != last_signal['signal_type']:
            return True
        
        # Check for significant timing change (>0.2)
        timing_diff = abs(new_signal['timing_value'] - last_signal['timing_value'])
        if timing_diff > 0.2:
            return True
        
        return False
    
    def _meets_alert_criteria(self, signal: Dict) -> bool:
        """检查信号是否满足报警条件"""
        timing_value = abs(signal.get('timing_value', 0))
        confidence = signal.get('confidence', 0)
        
        # 必须同时满足timing和置信度阈值
        return (timing_value >= self.alert_timing_threshold and
                confidence >= self.alert_confidence_threshold)

    async def _fetch_cached_data(self, processor, symbol: str, days: int, timeframe: str):
        """获取缓存的K线数据，如果没有则从API获取并缓存"""
        try:
            # 构建Redis键名
            cache_key = f"tet:kline:{timeframe}:{symbol.replace('/', '_')}"
            timestamp_key = f"tet:timestamp:{timeframe}:{symbol.replace('/', '_')}"

            # 检查缓存
            cached_data = await processor.redis_client.get(cache_key)
            if cached_data:
                try:
                    data_info = json.loads(cached_data)
                    last_update = datetime.fromisoformat(data_info['last_update'])

                    # 如果数据在5分钟内更新过，使用缓存
                    if (datetime.now() - last_update).total_seconds() < 300:
                        from io import StringIO
                        df = pd.read_json(StringIO(data_info['ohlcv_data']), orient='index')
                        df.index = pd.to_datetime(df.index)
                        logger.info(f"{symbol}: 使用缓存数据 (更新时间: {last_update.strftime('%H:%M:%S')})")
                        return df
                except Exception as e:
                    logger.debug(f"{symbol}: 缓存数据解析失败: {e}")

            # 缓存过期或不存在，从API获取新数据
            logger.info(f"{symbol}: 从API获取新数据...")
            data = await processor.fetch_historical_data(symbol, days, timeframe)

            if not data.empty:
                # 缓存数据（30分钟过期）
                await self._cache_kline_data(processor, symbol, data, timeframe)

            return data

        except Exception as e:
            logger.error(f"获取缓存数据失败 {symbol}: {e}")
            # 降级到直接API调用
            return await processor.fetch_historical_data(symbol, days, timeframe)

    async def _cache_kline_data(self, processor, symbol: str, data: pd.DataFrame, timeframe: str):
        """缓存K线数据到Redis"""
        try:
            cache_key = f"tet:kline:{timeframe}:{symbol.replace('/', '_')}"
            timestamp_key = f"tet:timestamp:{timeframe}:{symbol.replace('/', '_')}"

            # 确保DataFrame索引唯一
            if data.index.duplicated().any():
                data = data[~data.index.duplicated(keep='last')]

            now = datetime.now()
            data_info = {
                "ohlcv_data": data.to_json(orient='index', date_format='iso'),
                "last_update": now.isoformat(),
                "data_start": data.index[0].isoformat(),
                "data_end": data.index[-1].isoformat(),
                "candle_count": len(data),
                "timeframe": timeframe
            }

            # 存储数据（30分钟过期）
            await processor.redis_client.setex(cache_key, 1800, json.dumps(data_info))
            await processor.redis_client.setex(timestamp_key, 1800, now.isoformat())

            logger.debug(f"{symbol}: K线数据已缓存 ({len(data)}条记录)")

        except Exception as e:
            logger.error(f"缓存K线数据失败 {symbol}: {e}")

    async def _update_signal_leaderboard(self, symbol: str, signal: Dict):
        """更新信号排行榜 - 支持多时间框架"""
        try:
            # 需要一个Redis客户端连接
            if not hasattr(self, 'redis_client') or not self.redis_client:
                # 初始化Redis连接
                import redis.asyncio as redis
                from core.config import signal_db
                self.redis_client = await redis.from_url(signal_db)

            timing_value = signal.get('timing_value', 0)
            timeframe = self.timeframe

            # 验证timing_value是否为有效的数值
            if not isinstance(timing_value, (int, float)) or np.isnan(timing_value) or np.isinf(timing_value):
                logger.warning(f"Invalid timing_value for {symbol}: {timing_value}, skipping leaderboard update")
                return

            # 确保timing_value是Python float类型
            timing_value = float(timing_value)

            # 验证并清理其他数值字段
            def safe_float(value, default=0.0):
                """安全转换为float，处理NaN和inf"""
                try:
                    val = float(value) if value is not None else default
                    if np.isnan(val) or np.isinf(val):
                        return default
                    return val
                except (ValueError, TypeError):
                    return default

            # 存储信号详情数据（1小时过期）
            signal_key = f"tet:signal:{timeframe}:{symbol.replace('/', '_')}"
            signal_detail = {
                'symbol': symbol,
                'signal_type': signal.get('signal_type', 'UNKNOWN'),
                'timing_indicator': timing_value,
                'anchored_trend': safe_float(signal.get('trend_value', 0)),
                'emotion_index': safe_float(signal.get('emotion_value', 0)),
                'confidence': safe_float(signal.get('confidence', 0)),
                'price': safe_float(signal.get('price', 0)),
                'explanation': signal.get('explanation', ''),
                'calculated_at': datetime.now().isoformat(),
                'timeframe': timeframe
            }
            await self.redis_client.setex(signal_key, 3600, json.dumps(signal_detail))

            # 买入信号排行榜（timing_indicator > 1.0）
            if timing_value > 1.0:
                await self.redis_client.zadd(
                    f"tet:leaderboard:{timeframe}:buy",
                    {symbol: timing_value}
                )

            # 卖出信号排行榜（timing_indicator < -1.0）
            if timing_value < -1.0:
                await self.redis_client.zadd(
                    f"tet:leaderboard:{timeframe}:sell",
                    {symbol: abs(timing_value)}
                )

            # 全部信号列表（按绝对值排序）
            await self.redis_client.zadd(
                f"tet:leaderboard:{timeframe}:all",
                {symbol: abs(timing_value)}
            )

            # 设置排行榜过期时间（1小时）
            await self.redis_client.expire(f"tet:leaderboard:{timeframe}:buy", 3600)
            await self.redis_client.expire(f"tet:leaderboard:{timeframe}:sell", 3600)
            await self.redis_client.expire(f"tet:leaderboard:{timeframe}:all", 3600)

        except Exception as e:
            logger.error(f"更新排行榜失败: {e}")

    async def save_signal(self, symbol: str, signal: Dict):
        """Save signal to Redis history and update last signal"""

        # Update history
        if symbol not in self.signal_history:
            self.signal_history[symbol] = []

        signal_record = {
            'timestamp': datetime.now().isoformat(),
            'signal_type': signal['signal_type'],
            'timing_value': signal['timing_value'],
            'confidence': signal['confidence'],
            'price': signal['price']
        }

        self.signal_history[symbol].append(signal_record)

        # Keep only last 100 signals per symbol
        if len(self.signal_history[symbol]) > 100:
            self.signal_history[symbol] = self.signal_history[symbol][-100:]

        # Update last signal
        self.last_signals[symbol] = signal

        # Update leaderboard
        await self._update_signal_leaderboard(symbol, signal)

        # Save to Redis instead of file
        await self._save_signal_history_to_redis()

    async def _save_signal_history_to_redis(self):
        """Save signal history to Redis"""
        try:
            # 需要一个Redis客户端连接
            if not hasattr(self, 'redis_client') or not self.redis_client:
                # 初始化Redis连接
                import redis.asyncio as redis
                from core.config import signal_db
                self.redis_client = await redis.from_url(signal_db)

            # 保存信号历史到Redis (24小时过期)
            history_key = f"tet:signal_history:{self.timeframe}"
            await self.redis_client.setex(
                history_key, 86400, json.dumps(self.signal_history, default=str)
            )

            logger.debug("信号历史已保存到Redis")

        except Exception as e:
            logger.error(f"保存信号历史到Redis失败: {e}")

    async def _load_signal_history_from_redis(self):
        """Load signal history from Redis on startup"""
        try:
            # 需要一个Redis客户端连接
            if not hasattr(self, 'redis_client') or not self.redis_client:
                # 初始化Redis连接
                import redis.asyncio as redis
                from core.config import signal_db
                self.redis_client = await redis.from_url(signal_db)

            # 从Redis加载信号历史
            history_key = f"tet:signal_history:{self.timeframe}"
            cached_history = await self.redis_client.get(history_key)

            if cached_history:
                self.signal_history = json.loads(cached_history)
                logger.info(f"从Redis加载信号历史成功，包含{len(self.signal_history)}个交易对的历史记录")
            else:
                logger.info("Redis中未找到信号历史记录，使用空历史")
                self.signal_history = {}

        except Exception as e:
            logger.error(f"从Redis加载信号历史失败: {e}")
            self.signal_history = {}

    def print_signal(self, symbol: str, signal: Dict, is_new: bool = False):
        """Print formatted signal to console"""
        
        color = signal['color']
        # 转换为东八区时间
        utc_time = pd.to_datetime(signal['timestamp'])
        beijing_tz = pytz.timezone('Asia/Shanghai')
        if utc_time.tz is None:
            utc_time = utc_time.tz_localize('UTC')
        beijing_time = utc_time.tz_convert(beijing_tz)
        timestamp = beijing_time.strftime('%H:%M:%S')
        
        # Status indicator
        status = "🆕 NEW" if is_new else "   "
        
        print(f"{status} {color}{signal['signal_type']:12}{Style.RESET_ALL} "
              f"{symbol:12} ${signal['price']:8.6f} "
              f"时机:{signal['timing_value']:6.3f} "
              f"信心:{signal['confidence']:5.1f}% "
              f"[{self.timeframe}] [{timestamp}]")
        
        if is_new and signal['urgency'] == 'HIGH':
            print(f"     {Fore.CYAN}>>> {signal['explanation']}{Style.RESET_ALL}")
    
    async def print_summary(self, all_signals: Dict):
        """Print summary of all current signals"""

        # Clear screen (optional)
        # os.system('cls' if os.name == 'nt' else 'clear')

        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}实时买卖信号监控 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}时间框架: {self.timeframe} | 回看期: {self.lookback_days}天{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")

        # Count signals
        signal_counts = {'STRONG_BUY': 0, 'BUY': 0, 'HOLD': 0, 'SELL': 0, 'STRONG_SELL': 0}
        for signal in all_signals.values():
            if signal:
                signal_counts[signal['signal_type']] += 1

        print(f"信号统计: 强买{signal_counts['STRONG_BUY']} | "
              f"买{signal_counts['BUY']} | "
              f"持有{signal_counts['HOLD']} | "
              f"卖{signal_counts['SELL']} | "
              f"强卖{signal_counts['STRONG_SELL']}")
        print()

        # Print signals sorted by timing value
        valid_signals = [(k, v) for k, v in all_signals.items() if v is not None]
        valid_signals.sort(key=lambda x: x[1]['timing_value'], reverse=True)

        for symbol, signal in valid_signals:
            is_new = self.check_signal_change(symbol, signal)
            self.print_signal(symbol, signal, is_new)
            if is_new:
                await self.save_signal(symbol, signal)
                # Send notification for signals meeting alert thresholds
                if self._meets_alert_criteria(signal):
                    self.send_notification(symbol, signal)
    
    def send_dingtalk_alert(self, symbol: str, signal: Dict):
        """发送钉钉告警 - 仅针对满足阈值条件的信号"""
        if not self.dingtalk:
            return
            
        # 只有满足报警阈值的信号才发送告警
        if not self._meets_alert_criteria(signal):
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal['signal_type'] == 'STRONG_BUY' else "🔻"
        signal_color = "绿色" if signal['signal_type'] == 'STRONG_BUY' else "红色"
        
        title = f"🔔 邪修MACD信号 - {symbol}"

        text_lines = [
            f"## {signal_emoji} **{signal['signal_type']}**",
            f"**交易对:** {symbol}",
            f"**价格:** ${signal['price']:.6f}",
            f"**指标:** {signal['timing_value']:.3f}",
            f"**置信度:** {signal['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        # 发送钉钉告警 (60秒冷却时间避免刷屏，按交易对分别计时)
        self.dingtalk.send(title, text_lines, cooldown=60, symbol=symbol)
        
    def send_telegram_alert(self, symbol: str, signal: Dict):
        """发送Telegram告警 - 仅针对满足阈值条件的信号"""
        if not self.telegram:
            return
            
        # 只有满足报警阈值的信号才发送告警
        if not self._meets_alert_criteria(signal):
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal['signal_type'] == 'STRONG_BUY' else "🔻"
        
        title = f"🔔 邪修MACD信号 - {symbol}"

        text_lines = [
            f"## {signal_emoji} **{signal['signal_type']}**",
            f"**交易对:** {symbol}",
            f"**价格:** ${signal['price']:.6f}",
            f"**指标:** {signal['timing_value']:.3f}",
            f"**置信度:** {signal['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        
        # 发送Telegram告警 (60秒冷却时间避免刷屏，按交易对分别计时)
        self.telegram.send(title, text_lines, cooldown=60, symbol=symbol)
        
    def send_notification(self, symbol: str, signal: Dict):
        """发送通知 - 集成钉钉、Telegram告警和系统通知"""
        # 发送钉钉告警
        self.send_dingtalk_alert(symbol, signal)
        
        # 发送Telegram告警
        self.send_telegram_alert(symbol, signal)
        
        # 继续发送系统通知（如果可用）
        try:
            from plyer import notification
            
            if signal['signal_type'] in ['STRONG_BUY', 'STRONG_SELL']:
                title = f"交易信号: {symbol}"
                message = f"{signal['signal_type']}\n价格: ${signal['price']:.2f}\n时机: {signal['timing_value']:.3f}"
                
                notification.notify(
                    title=title,
                    message=message,
                    timeout=10
                )
        except ImportError:
            # plyer not available, skip notifications
            pass
        except Exception as e:
            logger.debug(f"系统通知发送失败: {e}")
    
    async def monitor_symbols(self):
        """Monitor all symbols for signals"""

        # Load signal history from Redis on startup
        await self._load_signal_history_from_redis()

        while True:
            try:
                print(f"\n{Fore.YELLOW}正在扫描 {len(self.symbols)} 个交易对...{Style.RESET_ALL}")
                
                # 分批处理币种，避免同时发送太多请求
                batch_size = 15  # 减少批次大小以减少连接压力
                indicators_results = []
                
                for i in range(0, len(self.symbols), batch_size):
                    batch_symbols = self.symbols[i:i + batch_size]
                    print(f"  处理批次 {i//batch_size + 1}: {', '.join(batch_symbols)}")
                    
                    # 处理当前批次
                    batch_tasks = [self.get_latest_indicators(symbol) for symbol in batch_symbols]
                    batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
                    indicators_results.extend(batch_results)
                    
                    # 批次之间的延迟增加
                    if i + batch_size < len(self.symbols):
                        await asyncio.sleep(1.0)  # 增加延迟减少连接压力
                
                # Process results
                all_signals = {}
                for i, result in enumerate(indicators_results):
                    symbol = self.symbols[i]
                    
                    if isinstance(result, Exception):
                        logger.error(f"Error processing {symbol}: {result}")
                        all_signals[symbol] = None
                        continue
                    
                    if result is None:
                        all_signals[symbol] = None
                        continue
                    
                    # Generate signal
                    signal = self.analyze_signal(result)
                    all_signals[symbol] = signal
                
                # Display results
                await self.print_summary(all_signals)
                
                # Wait before next scan
                print(f"\n{Fore.CYAN}等待下次扫描... ({self.scan_interval}秒后刷新){Style.RESET_ALL}")
                await asyncio.sleep(self.scan_interval)
                
            except KeyboardInterrupt:
                print(f"\n{Fore.YELLOW}用户中断，正在退出...{Style.RESET_ALL}")
                break
            except Exception as e:
                logger.error(f"监控循环错误: {e}")
                print(f"{Fore.RED}发生错误: {e}，5秒后重试...{Style.RESET_ALL}")
                await asyncio.sleep(5)
        
        # Final cleanup - close any remaining connections
        print(f"{Fore.CYAN}正在清理资源...{Style.RESET_ALL}")
        await self.cleanup()
        await asyncio.sleep(1.0)  # Give time for final cleanup

    async def cleanup(self):
        """清理资源，包括Redis连接"""
        try:
            if self.redis_client:
                await self.redis_client.close()
                logger.info("Redis connection closed")
        except Exception as e:
            logger.warning(f"Error closing Redis connection: {e}")

async def main():
    """Main function"""
    import argparse

    parser = argparse.ArgumentParser(description='TET实时信号监控服务')
    parser.add_argument('--timeframe', type=str, default='15m', help='时间框架 (15m, 1h, 4h, 1d)')
    parser.add_argument('--lookback-days', type=int, default=30, help='历史数据天数')
    parser.add_argument('--scan-interval', type=int, default=60, help='扫描间隔（秒）')

    args = parser.parse_args()

    # Import symbols from config file
    try:
        # Core path already added at module level

        from core.config import DEFAULT_SYMBOLS
        default_symbols = DEFAULT_SYMBOLS
        logger.info(f"✅ 已从config.py加载 {len(default_symbols)} 个交易对")
    except ImportError as e:
        # Fallback to hardcoded symbols if config import fails
        default_symbols = [
            'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'XRP/USDT', 'ADA/USDT',
            'DOGE/USDT', 'MATIC/USDT', 'SOL/USDT', 'DOT/USDT', 'AVAX/USDT',
            'LINK/USDT', 'UNI/USDT', 'LTC/USDT', 'ALGO/USDT', 'VET/USDT'
        ]
        logger.warning(f"⚠️ 无法从config.py导入交易对列表: {e}，使用默认列表")

    print(f"{Fore.GREEN}启动实时买卖信号监控器{Style.RESET_ALL}")
    print(f"监控币种: {', '.join(default_symbols)}")
    print(f"时间框架: {args.timeframe}")
    print(f"历史数据: {args.lookback_days}天")
    print(f"扫描间隔: {args.scan_interval}秒")
    print("\n按 Ctrl+C 退出\n")

    # Create monitor
    monitor = RealTimeSignalMonitor(
        symbols=default_symbols,
        timeframe=args.timeframe,
        lookback_days=args.lookback_days
    )

    # Apply scan interval
    monitor.scan_interval = args.scan_interval
    
    try:
        await monitor.monitor_symbols()
    except KeyboardInterrupt:
        print(f"\n{Fore.GREEN}监控已停止{Style.RESET_ALL}")
        return 0
    
    return 0

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)