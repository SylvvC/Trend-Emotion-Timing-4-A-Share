"""
Fast Scanner (test_indicators standalone)

说明：独立版本的快速扫描器，尽量保持与 services/fast_scanner.py 相同的外部行为
（数据、Redis、告警、交易对接），但完全移除 TET 三重验证，信号与开仓规则
采用 backtest/test_indicators.py 的逻辑。便于独立测试运行与快速回滚。
"""

import asyncio
import json
import logging
import os
import sys
import time
from datetime import datetime
from io import StringIO
from typing import Dict, List, Optional

import numpy as np
import pandas as pd

# 路径设置
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, 'core'))

from core.data_processor import CryptoDataProcessor
from core.technical_indicators import TechnicalIndicators
from core.anchoring_mechanism import AnchoringMechanism
from core.futures_trader import FuturesTrader

import requests
import hmac
import hashlib
import base64
import urllib.parse

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# 告警组件（与原 fast_scanner 保持一致）
class DingTalk:
    def __init__(self, webhook: str, secret: str = None):
        self.webhook = webhook
        self.secret = secret
        self._last_alert_ts = {}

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
        key = symbol if symbol else 'global'
        now = time.time()
        if key in self._last_alert_ts and now - self._last_alert_ts[key] < cooldown:
            return
        self._last_alert_ts[key] = now
        content = "\n".join(text_lines)
        payload = {"msgtype": "markdown", "markdown": {"title": title, "text": content}}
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
        self._last_alert_ts = {}
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    def send(self, title: str, text_lines: List[str], cooldown: int = 60, symbol: str = None):
        if not self.bot_token or not self.chat_id:
            logger.warning("[Telegram] Bot token or chat ID not configured")
            return
        key = symbol if symbol else 'global'
        now = time.time()
        if key in self._last_alert_ts and now - self._last_alert_ts[key] < cooldown:
            logger.info(f"[Telegram] Cooldown active for {key}, skipping message. Last sent: {now - self._last_alert_ts[key]:.1f}s ago")
            return
        self._last_alert_ts[key] = now
        logger.info(f"[Telegram] Sending message to chat {self.chat_id}")
        content = "\n".join(text_lines)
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
        payload = {"chat_id": self.chat_id, "text": final_message, "disable_web_page_preview": True}
        try:
            from requests.adapters import HTTPAdapter
            from urllib3.util.retry import Retry
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            retry_strategy = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["POST"])
            session = requests.Session()
            adapter = HTTPAdapter(max_retries=retry_strategy)
            session.mount("https://", adapter)
            configs = [{"verify": True, "timeout": 15}, {"verify": False, "timeout": 15}, {"verify": True, "timeout": 30}]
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


class FastScannerNew:
    """独立快速扫描器（test_indicators 规则）"""

    def __init__(
        self,
        dingtalk_webhook: str = None,
        dingtalk_secret: str = None,
        telegram_bot_token: str = None,
        telegram_chat_id: str = None,
        enable_trading: bool = False,
        api_key: str = None,
        api_secret: str = None,
        test_trading: bool = False,
        max_positions: int = 10,
        stop_loss_pct: float = 0.03,
        take_profit_pct: float = 0.08,
        timeframe: str = "15m",
        enable_martingale: bool = False,
        martingale_max_levels: int = 3,
        martingale_multiplier: float = 2.0,
        enable_enhanced_indicators: bool = False,
        # 退出偏好：优先使用反向信号平仓（默认True）。如果你显式配置止盈/止损，请置为False。
        prefer_counter_exit: bool = True,
        # test_indicators 相关参数
        buy_threshold: float = 1.0,
        sell_threshold: float = -1.0,
        trend_threshold: float = 0.5,
        emotion_neutral_threshold: float = 0.2,
        extreme_emotion_threshold: float = 0.5,
        exit_long_threshold: float = 0.0,
        exit_short_threshold: float = 0.0,
        cooldown_bars: int = 4,
        use_strict_counter_exit: bool = False,
        counter_exit_threshold: float = 1.0,
        min_hold_bars: int = 4,
    ):
        # 告警
        self.dingtalk = DingTalk(dingtalk_webhook, dingtalk_secret) if dingtalk_webhook else None
        self.telegram = Telegram(telegram_bot_token, telegram_chat_id) if telegram_bot_token and telegram_chat_id else None

        # 告警阈值（默认按强信号触发）
        self.alert_confidence_threshold = 75
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        # test_indicators 参数初始化
        self.trend_threshold = trend_threshold
        self.emotion_neutral_threshold = emotion_neutral_threshold
        self.extreme_emotion_threshold = extreme_emotion_threshold
        self.exit_long_threshold = exit_long_threshold
        self.exit_short_threshold = exit_short_threshold
        self.cooldown_bars = cooldown_bars
        self.use_strict_counter_exit = use_strict_counter_exit
        self.counter_exit_threshold = counter_exit_threshold
        self.min_hold_bars = min_hold_bars

        # 交易
        self.enable_trading = enable_trading
        self.test_trading = test_trading
        self.futures_trader = None
        self.max_positions = max_positions
        # 风控参数：直接使用传入值（None 表示不启用 TP/SL），由 FuturesTrader 自身处理默认值
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        # 测试交易只开一次的标志
        self.test_trade_executed = False
        # 退出偏好设置
        self.prefer_counter_exit = prefer_counter_exit
        if (enable_trading or test_trading) and api_key and api_secret:
            self.futures_trader = FuturesTrader(
                api_key=api_key,
                api_secret=api_secret,
                leverage=20,
                position_size_usdt=100.0,
                testnet=False,
                dingtalk_webhook=dingtalk_webhook,
                dingtalk_secret=dingtalk_secret,
                max_positions=self.max_positions,
                stop_loss_pct=self.stop_loss_pct,
                take_profit_pct=self.take_profit_pct,
                enable_martingale=enable_martingale,
                martingale_max_levels=martingale_max_levels,
                martingale_multiplier=martingale_multiplier,
            )

        # 数据与指标
        self.data_processor = CryptoDataProcessor()
        self.ti = TechnicalIndicators(enable_enhanced_indicators=enable_enhanced_indicators)
        self.am = AnchoringMechanism()
        self.enable_enhanced_indicators = enable_enhanced_indicators

        # 时间框架与扫描
        self.timeframe = timeframe
        self.scan_interval = 60
        self.is_running = False

        # 状态
        self.last_signals: Dict[str, Dict] = {}
        self.emotion_history: Dict[str, List[float]] = {}
        self.emotion_history_length = 10
        self.ti_state: Dict[str, Dict] = {}

        # 交易对列表
        self.symbols = [
            "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "DOGE/USDT",
            "OP/USDT", "PEPE/USDT", "PEOPLE/USDT", "BOME/USDT",
            "ARB/USDT", "MATIC/USDT", "FTM/USDT", "SAND/USDT", "AXS/USDT",
            "NEAR/USDT", "ALGO/USDT", "XLM/USDT", "LIT/USDT", "MKR/USDT"
        ]

    async def __aenter__(self):
        await self.data_processor.initialize()
        if self.futures_trader:
            await self.futures_trader.initialize_exchange()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.data_processor.cleanup()
        if self.futures_trader:
            await self.futures_trader.cleanup()

    # Redis 键
    def _get_signal_redis_key(self, symbol: str) -> str:
        return f"tet:signal:{self.timeframe}:{symbol.replace('/', '_')}"

    def _get_emotion_history_redis_key(self, symbol: str) -> str:
        return f"tet:emotion_history:{self.timeframe}:{symbol.replace('/', '_')}"

    async def _load_emotion_history_from_redis(self, symbol: str) -> None:
        try:
            redis_key = self._get_emotion_history_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)
            if cached_data:
                emotion_data = json.loads(cached_data)
                emotions = [item['emotion'] for item in emotion_data[-self.emotion_history_length:]]
                self.emotion_history[symbol] = emotions
            else:
                self.emotion_history[symbol] = []
        except Exception:
            self.emotion_history[symbol] = []

    async def _store_emotion_history_to_redis(self, symbol: str, emotion_value: float, sign_changed: bool) -> None:
        try:
            redis_key = self._get_emotion_history_redis_key(symbol)
            existing_data = []
            cached_data = await self.data_processor.redis_client.get(redis_key)
            if cached_data:
                existing_data = json.loads(cached_data)
            new_entry = {
                "timestamp": datetime.now().isoformat(),
                "emotion": emotion_value,
                "sign_changed": sign_changed,
                "timeframe": self.timeframe
            }
            existing_data.append(new_entry)
            if len(existing_data) > 50:
                existing_data = existing_data[-50:]
            await self.data_processor.redis_client.setex(
                redis_key,
                7 * 24 * 3600,
                json.dumps(existing_data)
            )
        except Exception:
            pass

    async def _detect_emotion_sign_change(self, symbol: str, current_emotion: float) -> bool:
        if symbol not in self.emotion_history:
            await self._load_emotion_history_from_redis(symbol)
        history = self.emotion_history[symbol]
        history.append(current_emotion)
        if len(history) > self.emotion_history_length:
            history.pop(0)
        if len(history) < 2:
            asyncio.create_task(self._store_emotion_history_to_redis(symbol, current_emotion, False))
            return False
        prev_emotion = history[-2]
        sign_changed = (prev_emotion > 0 and current_emotion < 0) or (prev_emotion < 0 and current_emotion > 0)
        asyncio.create_task(self._store_emotion_history_to_redis(symbol, current_emotion, sign_changed))
        return sign_changed

    async def load_cached_data_for_timeframe(self, symbol: str, timeframe: str) -> Optional[Dict]:
        try:
            key = f"tet:kline:{timeframe}:{symbol.replace('/', '_')}"
            data_info_raw = await self.data_processor.redis_client.hgetall(key)
            if not data_info_raw:
                return None
            last_update_str = data_info_raw.get('last_update'.encode())
            ohlcv_bytes = data_info_raw.get('ohlcv_data'.encode())
            if not last_update_str or not ohlcv_bytes:
                return None
            df = pd.read_json(StringIO(ohlcv_bytes.decode()), orient='index')
            df.index = pd.to_datetime(df.index)
            df.sort_index(inplace=True)
            processed = self.data_processor.process_market_data(df)
            return processed
        except Exception as e:
            logger.error(f"{symbol}[{timeframe}]: 加载缓存失败: {e}")
            return None

    def _meets_alert_criteria(self, signal_data: Dict) -> bool:
        timing_value = signal_data.get('timing_indicator', 0.0)
        confidence = signal_data.get('confidence', 0.0)
        signal_type = signal_data.get('signal_type', 'HOLD')
        if signal_type == 'HOLD':
            return False
        if 'BUY' in signal_type:
            timing_ok = timing_value >= self.buy_threshold
        elif 'SELL' in signal_type:
            timing_ok = timing_value <= self.sell_threshold
        else:
            timing_ok = abs(timing_value) >= 1.5
        confidence_ok = confidence >= self.alert_confidence_threshold
        return timing_ok and confidence_ok

    def send_dingtalk_alert(self, symbol: str, signal_data: Dict):
        if not self.dingtalk:
            return
        if not self._meets_alert_criteria(signal_data):
            return
        signal_emoji = "🚀" if signal_data['signal_type'] == 'STRONG_BUY' else "📻"
        title = f"📊 邪修MACD信号 - {symbol}"
        text_lines = [
            f"## {signal_emoji} **{signal_data['signal_type']}**",
            f"**交易对** {symbol}",
            f"**价格:** ${signal_data['price']:.6f}",
            f"**指标:** {signal_data['timing_indicator']:.3f}",
            f"**置信度** {signal_data['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        self.dingtalk.send(title, text_lines, cooldown=60, symbol=symbol)

    def send_telegram_alert(self, symbol: str, signal_data: Dict):
        if not self.telegram:
            return
        if not self._meets_alert_criteria(signal_data):
            return
        signal_emoji = "🚀" if signal_data['signal_type'] == 'STRONG_BUY' else "📻"
        title = f"📊 邪修MACD信号 - {symbol}"
        text_lines = [
            f"## {signal_emoji} **{signal_data['signal_type']}**",
            f"**交易对** {symbol}",
            f"**价格:** ${signal_data['price']:.6f}",
            f"**指标:** {signal_data['timing_indicator']:.3f}",
            f"**置信度** {signal_data['confidence']:.1f}%",
            f"**时间框架:** {self.timeframe}",
            f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
        ]
        self.telegram.send(title, text_lines, cooldown=60, symbol=symbol)

    def send_notification(self, symbol: str, signal_data: Dict):
        self.send_dingtalk_alert(symbol, signal_data)
        self.send_telegram_alert(symbol, signal_data)

    async def _extract_latest_signal(self, symbol: str, indicators: Dict, market_data: Dict = None) -> Optional[Dict]:
        try:
            timing_indicator = indicators['timing_indicator']
            anchored_trend = indicators['anchored_trend']
            emotion_index = indicators['emotion_index']
            trend_score = indicators.get('trend_score', anchored_trend)
            array_len = len(timing_indicator)
            if array_len < 2:
                return None
            latest_idx = array_len - 1
            prev_idx = array_len - 2
            timing_curr = float(timing_indicator[latest_idx])
            timing_prev = float(timing_indicator[prev_idx])
            anchored_curr = float(anchored_trend[latest_idx])
            emotion_curr = float(emotion_index[latest_idx])
            trend_curr = float(trend_score[latest_idx]) if hasattr(trend_score, '__getitem__') else float(trend_score)
            latest_price = 0.0
            if market_data and 'close' in market_data:
                try:
                    latest_price = float(market_data['close'][latest_idx])
                except Exception:
                    latest_price = float(market_data['close'][-1]) if len(market_data['close']) > 0 else 0.0

            # 情绪 gating：低情绪或符号变化
            low_emotion = abs(emotion_curr) < self.emotion_neutral_threshold
            emotion_sign_changed = await self._detect_emotion_sign_change(symbol, emotion_curr)

            # 冷却状态
            st = self.ti_state.setdefault(symbol, {'last_long_entry_idx': None, 'last_short_entry_idx': None})

            # 上/下穿
            crossed_buy_up = (timing_curr > self.buy_threshold and timing_prev <= self.buy_threshold)
            crossed_sell_down = (timing_curr < self.sell_threshold and timing_prev >= self.sell_threshold)

            signal_type = 'HOLD'
            reason = ''
            exit_long = False
            exit_short = False

            # 多头进场
            if (
                crossed_buy_up and
                anchored_curr > self.trend_threshold and
                (low_emotion or emotion_sign_changed) and
                (st['last_long_entry_idx'] is None or latest_idx - st['last_long_entry_idx'] >= self.cooldown_bars)
            ):
                signal_type = 'BUY'
                reason = 'Timing upcross & anchored_trend>thr & low_emotion/anchored'
                st['last_long_entry_idx'] = latest_idx

            # 空头进场
            elif (
                crossed_sell_down and
                anchored_curr < -self.trend_threshold and
                (low_emotion or emotion_sign_changed) and
                (st['last_short_entry_idx'] is None or latest_idx - st['last_short_entry_idx'] >= self.cooldown_bars)
            ):
                signal_type = 'SELL'
                reason = 'Timing downcross & anchored_trend<-thr & low_emotion/anchored'
                st['last_short_entry_idx'] = latest_idx

            else:
                # 出场建议
                timing_falling = timing_curr < timing_prev
                timing_rising = timing_curr > timing_prev
                if self.use_strict_counter_exit:
                    exit_long = (timing_curr < -self.counter_exit_threshold and timing_prev >= -self.counter_exit_threshold)
                    exit_short = (timing_curr > self.counter_exit_threshold and timing_prev <= self.counter_exit_threshold)
                else:
                    exit_long = (
                        (timing_curr < self.exit_long_threshold and timing_prev >= self.exit_long_threshold)
                        or (anchored_curr <= 0 and float(anchored_trend[prev_idx]) > 0)
                        or (emotion_curr > self.extreme_emotion_threshold and timing_falling)
                    )
                    exit_short = (
                        (timing_curr > self.exit_short_threshold and timing_prev <= self.exit_short_threshold)
                        or (anchored_curr >= 0 and float(anchored_trend[prev_idx]) < 0)
                        or (emotion_curr < -self.extreme_emotion_threshold and timing_rising)
                    )

            # 强弱映射：阈值即强信号
            strong_type = signal_type
            if signal_type == 'BUY' and timing_curr >= self.buy_threshold:
                strong_type = 'STRONG_BUY'
            elif signal_type == 'SELL' and timing_curr <= self.sell_threshold:
                strong_type = 'STRONG_SELL'

            confidence = min(abs(timing_curr) / 2.0, 1.0) * 100
            explanation = f"test_indicators: {strong_type} | timing={timing_curr:.3f}, anchored={anchored_curr:.3f}, emotion={emotion_curr:.3f}, trend={trend_curr:.3f}"
            if reason:
                explanation += f" | {reason}"

            signal_result = {
                "symbol": symbol,
                "timing_indicator": timing_curr,
                "anchored_trend": anchored_curr,
                "emotion_index": emotion_curr,
                "trend_score": trend_curr,
                "signal_type": strong_type,
                "signal_strength": abs(timing_curr),
                "confidence": confidence,
                "explanation": explanation,
                "price": latest_price,
                "calculated_at": datetime.now().isoformat(),
                "data_points": array_len,
                "emotion_sign_changed": emotion_sign_changed,
                "filtered": True,
                "exit_recommendation": {
                    "exit_long": exit_long,
                    "exit_short": exit_short,
                    "min_hold_bars": self.min_hold_bars,
                },
            }
            return signal_result
        except Exception as e:
            logger.error(f"{symbol}: 提取信号失败: {e}")
            return None

    async def _calculate_single_timeframe_signal(self, symbol: str, timeframe: str) -> Optional[Dict]:
        try:
            market_data = await self.load_cached_data_for_timeframe(symbol, timeframe)
            if not market_data:
                return None
            prices = market_data['close']
            high = market_data['high']
            low = market_data['low']
            data_len = len(prices)
            if data_len < 50:
                return None
            if self.enable_enhanced_indicators:
                trend_score = self.ti.calculate_enhanced_trend_score(prices)
                emotion_index = self.ti.calculate_enhanced_emotion_index(high, low, prices)
            else:
                trend_score = self.ti.calculate_trend_score(prices)
                emotion_index = self.ti.calculate_emotion_index(high, low, prices)
            anchored_trend = self.am.calculate_anchored_trend_score(trend_score, emotion_index)
            timing_indicator = self.am.calculate_timing_indicator(anchored_trend, emotion_index)
            indicators = {
                'trend_score': trend_score,
                'emotion_index': emotion_index,
                'anchored_trend': anchored_trend,
                'timing_indicator': timing_indicator,
            }
            latest = await self._extract_latest_signal(symbol, indicators, market_data)
            return latest
        except Exception as e:
            logger.error(f"{symbol}: 信号计算失败: {e}")
            return None

    def check_signal_change(self, symbol: str, new_signal: Dict) -> bool:
        if symbol not in self.last_signals:
            return True
        last_signal = self.last_signals[symbol]
        if new_signal['signal_type'] != last_signal['signal_type']:
            return True
        timing_diff = abs(new_signal['timing_indicator'] - last_signal['timing_indicator'])
        return timing_diff > 0.05

    async def store_signal_result(self, symbol: str, signal_data: Dict):
        try:
            redis_key = self._get_signal_redis_key(symbol)
            await self.data_processor.redis_client.setex(redis_key, 3600, json.dumps(signal_data))
            is_new_signal = self.check_signal_change(symbol, signal_data)
            if is_new_signal:
                self.last_signals[symbol] = signal_data
                if self._meets_alert_criteria(signal_data):
                    self.send_notification(symbol, signal_data)
                # 交易执行（强信号触发）
                if self.futures_trader:
                    if self.test_trading:
                        # 测试模式：仅开一次
                        if not self.test_trade_executed:
                            success = await self._check_and_execute_trade(symbol, signal_data)
                            if success:
                                self.test_trade_executed = True
                    elif self.enable_trading:
                        await self._check_and_execute_trade(symbol, signal_data)
                    # 反向信号平仓：当未设置TP/SL或你更偏好反向信号退出
                    await self._check_and_execute_counter_exit(symbol, signal_data)
            else:
                pass
        except Exception as e:
            logger.error(f"{symbol}: 存储信号失败: {e}")

    async def _check_and_execute_trade(self, symbol: str, signal_data: Dict):
        try:
            if not self.futures_trader:
                return False
            signal_type = signal_data.get('signal_type', '')
            if signal_type in ['STRONG_BUY', 'STRONG_SELL']:
                return await self.futures_trader.handle_trading_signal(symbol, signal_data)
            return False
        except Exception as e:
            logger.error(f"{symbol}: 交易执行失败: {e}")
            return False

    async def _check_and_execute_counter_exit(self, symbol: str, signal_data: Dict):
        """根据反向信号触发平仓（优先级：当 prefer_counter_exit=True 时启用；
        如果你传入了止盈/止损参数，应将 prefer_counter_exit 置为 False）"""
        try:
            if not self.futures_trader or not getattr(self.futures_trader, 'active_positions', None):
                return False
            position = self.futures_trader.active_positions.get(symbol)
            if not position:
                return False
            side = str(position.get('side', '')).lower()
            signal_type = signal_data.get('signal_type', 'HOLD')

            # 若偏好使用TP/SL，则不启用反向信号出场
            if not self.prefer_counter_exit:
                return False

            # 多头遇到卖向信号；空头遇到买向信号
            if side == 'long' and signal_type in ['SELL', 'STRONG_SELL']:
                logger.info(f"↩️ {symbol}: 多头遇到反向信号 {signal_type}，执行平仓")
                return await self.futures_trader.close_position(symbol, reason="Counter signal exit")
            if side == 'short' and signal_type in ['BUY', 'STRONG_BUY']:
                logger.info(f"↩️ {symbol}: 空头遇到反向信号 {signal_type}，执行平仓")
                return await self.futures_trader.close_position(symbol, reason="Counter signal exit")
            return False
        except Exception as e:
            logger.error(f"{symbol}: 反向信号平仓失败: {e}")
            return False

    async def scan_all_symbols(self) -> Dict:
        start_time = time.time()
        successful = 0
        failed = 0
        results = {}
        for symbol in self.symbols:
            try:
                result = await self._calculate_single_timeframe_signal(symbol, self.timeframe)
                if result:
                    await self.store_signal_result(symbol, result)
                    results[symbol] = result
                    successful += 1
                else:
                    failed += 1
            except Exception as e:
                logger.error(f"{symbol}: 扫描失败: {e}")
                failed += 1
        elapsed = time.time() - start_time
        return {
            "timestamp": datetime.now().isoformat(),
            "successful_count": successful,
            "failed_count": failed,
            "total_symbols": len(self.symbols),
            "scan_time": elapsed,
            "timeframe": self.timeframe,
        }

    async def run_continuous(self):
        self.is_running = True
        logger.info(f"独立快速扫描器启动，间隔: {self.scan_interval}s，时间框架: {self.timeframe}")
        while self.is_running:
            try:
                summary = await self.scan_all_symbols()
                logger.info(f"本次扫描: 成功{summary['successful_count']}/{summary['total_symbols']}, 耗时{summary['scan_time']:.1f}s")
                await asyncio.sleep(self.scan_interval)
            except KeyboardInterrupt:
                self.is_running = False
                break

    async def run_single_scan(self) -> Dict:
        return await self.scan_all_symbols()


async def main():
    import argparse
    parser = argparse.ArgumentParser(description='独立快速扫描器 - test_indicators 机制')
    parser.add_argument('--once', action='store_true', help='只执行一次扫描')
    parser.add_argument('--interval', type=int, default=60, help='扫描间隔（秒）')
    parser.add_argument('--timeframe', type=str, default='15m', help='时间框架 (15m, 30m, 1h)')
    parser.add_argument('--dingtalk-webhook', type=str, help='钉钉Webhook')
    parser.add_argument('--dingtalk-secret', type=str, help='钉钉Secret')
    parser.add_argument('--telegram-token', type=str, help='Telegram Token')
    parser.add_argument('--telegram-chat-id', type=str, help='Telegram Chat ID')
    parser.add_argument('--enable-trading', action='store_true', help='启用合约交易')
    parser.add_argument('--test-trading', action='store_true', help='测试交易（只开一次）')
    parser.add_argument('--api-key', type=str, help='币安API Key')
    parser.add_argument('--api-secret', type=str, help='币安API Secret')
    # test_indicators 阈值
    parser.add_argument('--buy-threshold', type=float, default=1.0, help='买入阈值')
    parser.add_argument('--sell-threshold', type=float, default=-1.0, help='卖出阈值')
    parser.add_argument('--trend-threshold', type=float, default=0.7, help='锚定趋势阈值')
    parser.add_argument('--emotion-neutral-threshold', type=float, default=0.15, help='低情绪阈值')
    parser.add_argument('--extreme-emotion-threshold', type=float, default=0.5, help='极端情绪阈值')
    parser.add_argument('--exit-long-threshold', type=float, default=0.0, help='多头出场阈值')
    parser.add_argument('--exit-short-threshold', type=float, default=0.0, help='空头出场阈值')
    parser.add_argument('--cooldown-bars', type=int, default=8, help='入场冷却K线数')
    parser.add_argument('--use-strict-counter-exit', action='store_true', help='严格反向信号出场')
    parser.add_argument('--counter-exit-threshold', type=float, default=1.0, help='严格反向阈值')
    parser.add_argument('--min-hold-bars', type=int, default=8, help='最小持仓K线数')
    # 告警与出场策略
    parser.add_argument('--alert-confidence', type=float, default=75, help='告警置信度阈值(%)')
    parser.add_argument('--prefer-counter-exit', dest='prefer_counter_exit', action='store_true',
                        help='优先使用反向信号平仓(默认)')
    parser.add_argument('--no-prefer-counter-exit', dest='prefer_counter_exit', action='store_false',
                        help='禁用反向信号平仓(使用TP/SL)')
    parser.set_defaults(prefer_counter_exit=True)

    args = parser.parse_args()

    stop_loss_pct = None
    take_profit_pct = None
    async with FastScannerNew(
        dingtalk_webhook=args.dingtalk_webhook,
        dingtalk_secret=args.dingtalk_secret,
        telegram_bot_token=args.telegram_token,
        telegram_chat_id=args.telegram_chat_id,
        enable_trading=args.enable_trading,
        api_key=args.api_key,
        api_secret=args.api_secret,
        test_trading=args.test_trading,
        stop_loss_pct=stop_loss_pct,
        take_profit_pct=take_profit_pct,
        timeframe=args.timeframe,
        buy_threshold=args.buy_threshold,
        sell_threshold=args.sell_threshold,
        trend_threshold=args.trend_threshold,
        emotion_neutral_threshold=args.emotion_neutral_threshold,
        extreme_emotion_threshold=args.extreme_emotion_threshold,
        exit_long_threshold=args.exit_long_threshold,
        exit_short_threshold=args.exit_short_threshold,
        cooldown_bars=args.cooldown_bars,
        use_strict_counter_exit=args.use_strict_counter_exit,
        counter_exit_threshold=args.counter_exit_threshold,
        min_hold_bars=args.min_hold_bars,
        prefer_counter_exit=args.prefer_counter_exit,
    ) as scanner:
        # 应用告警置信度阈值
        scanner.alert_confidence_threshold = args.alert_confidence
        if args.interval != 60:
            scanner.scan_interval = args.interval
        if args.once:
            result = await scanner.run_single_scan()
            print(f"成功: {result['successful_count']}/{result['total_symbols']} | 耗时: {result['scan_time']:.1f}s")
        else:
            await scanner.run_continuous()


if __name__ == "__main__":
    asyncio.run(main())
