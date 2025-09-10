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

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from technical_indicators import TechnicalIndicators
from anchoring_mechanism import AnchoringMechanism

colorama.init()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('tet_signals.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ======================= 钉钉告警类 =======================
class DingTalk:
    def __init__(self, webhook: str, secret: str = None):
        self.webhook = webhook
        self.secret = secret
        self._last_alert_ts = 0

    def gen_dingtalk_signed_url(self, base_url, access_token, secret):
        timestamp = str(round(time.time() * 1000))
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        signed_url = f"{base_url}?access_token={access_token}&timestamp={timestamp}&sign={sign}"
        return signed_url

    def send(self, title: str, text_lines: List[str], cooldown: int = 60):
        if not self.webhook:
            return
        now = time.time()
        if now - self._last_alert_ts < cooldown:
            return
        self._last_alert_ts = now
        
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
                    logger.info(f"[DingTalk] Alert sent: {title}")
                    
        except Exception as e:
            logger.error(f"[DingTalk] error: {e}")

# ======================= Telegram告警类 =======================
class Telegram:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self._last_alert_ts = 0
        self.api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    def send(self, title: str, text_lines: List[str], cooldown: int = 60):
        if not self.bot_token or not self.chat_id:
            return
        
        now = time.time()
        if now - self._last_alert_ts < cooldown:
            return
        self._last_alert_ts = now
        
        # 构建消息内容 - 使用Markdown格式
        content = "\n".join(text_lines)
        # 转换为Telegram支持的Markdown格式
        content = content.replace("**", "*")  # Telegram使用单*表示粗体
        content = content.replace("## ", "📊 *")  # 标题转换
        content = content.replace("---", "━━━━━━━━━━")  # 分隔线
        content = content.replace("> ", "")  # 移除引用符号
        
        payload = {
            "chat_id": self.chat_id,
            "text": f"*{title}*\n\n{content}",
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }
        
        try:
            resp = requests.post(self.api_url, json=payload, timeout=10)
            
            if resp.status_code >= 300:
                logger.error(f"[Telegram] HTTP {resp.status_code}: {resp.text}")
            else:
                response_data = resp.json()
                if not response_data.get("ok"):
                    logger.error(f"[Telegram] API Error: {response_data}")
                else:
                    logger.info(f"[Telegram] Alert sent: {title}")
                    
        except Exception as e:
            logger.error(f"[Telegram] error: {e}")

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
        
        self.ti = TechnicalIndicators()
        self.am = AnchoringMechanism()
        
        # Signal storage
        self.signal_history = {}
        self.last_signals = {}
        
        # Alert thresholds
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0
        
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
        
        # Scan interval (can be overridden)
        self.scan_interval = 30
        
        logger.info(f"Initialized monitor for {len(symbols)} symbols with {timeframe} timeframe")
    
    async def get_latest_indicators(self, symbol: str) -> Optional[Dict]:
        """Get latest indicators for a symbol"""
        
        try:
            async with CryptoDataProcessor() as processor:
                # Fetch recent data
                data = await processor.fetch_historical_data(
                    symbol, self.lookback_days, self.timeframe
                )
                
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
    
    def analyze_signal(self, indicators: Dict) -> Dict:
        """Analyze indicators and generate trading signal"""
        
        timing = indicators['timing_indicator']
        trend = indicators['anchored_trend']
        emotion = indicators['emotion_index']
        price = indicators['price']
        
        # Determine signal type
        if timing > self.strong_buy_threshold:
            if timing > 1.5:
                signal_type = 'STRONG_BUY'
                color = Fore.GREEN + Back.BLACK
                urgency = 'HIGH'
            else:
                signal_type = 'BUY'
                color = Fore.LIGHTGREEN_EX
                urgency = 'MEDIUM'
        elif timing < self.strong_sell_threshold:
            if timing < -1.5:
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
    
    def save_signal(self, symbol: str, signal: Dict):
        """Save signal to history and update last signal"""
        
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
        
        # Save to file
        with open('signal_history.json', 'w') as f:
            json.dump(self.signal_history, f, indent=2, default=str)
    
    def print_signal(self, symbol: str, signal: Dict, is_new: bool = False):
        """Print formatted signal to console"""
        
        color = signal['color']
        timestamp = signal['timestamp'].strftime('%H:%M:%S')
        
        # Status indicator
        status = "🆕 NEW" if is_new else "   "
        
        print(f"{status} {color}{signal['signal_type']:12}{Style.RESET_ALL} "
              f"{symbol:12} ${signal['price']:8.2f} "
              f"时机:{signal['timing_value']:6.3f} "
              f"信心:{signal['confidence']:5.1f}% "
              f"[{timestamp}]")
        
        if is_new and signal['urgency'] == 'HIGH':
            print(f"     {Fore.CYAN}>>> {signal['explanation']}{Style.RESET_ALL}")
    
    def print_summary(self, all_signals: Dict):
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
                self.save_signal(symbol, signal)
                # Send notification for strong signals
                if signal['urgency'] == 'HIGH':
                    self.send_notification(symbol, signal)
    
    def send_dingtalk_alert(self, symbol: str, signal: Dict):
        """发送钉钉告警 - 仅针对STRONG_BUY/STRONG_SELL信号"""
        if not self.dingtalk:
            return
            
        # 只对强信号发送告警
        if signal['signal_type'] not in ['STRONG_BUY', 'STRONG_SELL']:
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal['signal_type'] == 'STRONG_BUY' else "🔻"
        signal_color = "绿色" if signal['signal_type'] == 'STRONG_BUY' else "红色"
        
        title = f"🎯 TET信号预警  - {symbol}"
        
        text_lines = [
            f"## {signal_emoji} **{signal['signal_type']}** 信号",
            f"---",
            f"**交易对:** {symbol}",
            f"**当前价格:** ${signal['price']:.4f}",
            f"**时机指标:** {signal['timing_value']:.3f}",
            f"**信心度:** {signal['confidence']:.1f}%",
            f"**时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"---",
            f"**解释:** {signal['explanation']}",
            f"",
            f"> 📊 **TET框架提示:**",
            f"> - 时机指标 > 1.5: 强买入信号 {signal_emoji if signal['signal_type'] == 'STRONG_BUY' else ''}",
            f"> - 时机指标 < -1.5: 强卖出信号 {signal_emoji if signal['signal_type'] == 'STRONG_SELL' else ''}",
            f"> - 建议结合实时行情和风险管理进行操作",
            f"",
            f"⚠️ **风险提示:** 本信号仅供参考，请谨慎决策！"
        ]
        
        # 发送钉钉告警 (60秒冷却时间避免刷屏)
        self.dingtalk.send(title, text_lines, cooldown=60)
        
    def send_telegram_alert(self, symbol: str, signal: Dict):
        """发送Telegram告警 - 仅针对STRONG_BUY/STRONG_SELL信号"""
        if not self.telegram:
            return
            
        # 只对强信号发送告警
        if signal['signal_type'] not in ['STRONG_BUY', 'STRONG_SELL']:
            return
        
        # 构建告警内容
        signal_emoji = "🚀" if signal['signal_type'] == 'STRONG_BUY' else "🔻"
        
        title = f"🎯 TET交易信号预警 - {symbol}"
        
        text_lines = [
            f"## {signal_emoji} **{signal['signal_type']}** 信号",
            f"---",
            f"**交易对:** {symbol}",
            f"**当前价格:** ${signal['price']:.4f}",
            f"**时机指标:** {signal['timing_value']:.3f}",
            f"**信心度:** {signal['confidence']:.1f}%",
            f"**时间:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"---",
            f"**解释:** {signal['explanation']}",
            f"",
            f"> 📊 **TET框架提示:**",
            f"> - 时机指标 > 1.5: 强买入信号 {signal_emoji if signal['signal_type'] == 'STRONG_BUY' else ''}",
            f"> - 时机指标 < -1.5: 强卖出信号 {signal_emoji if signal['signal_type'] == 'STRONG_SELL' else ''}",
            f"> - 建议结合实时行情和风险管理进行操作",
            f"",
            f"⚠️ **风险提示:** 本信号仅供参考，请谨慎决策！"
        ]
        
        # 发送Telegram告警 (60秒冷却时间避免刷屏)
        self.telegram.send(title, text_lines, cooldown=60)
        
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
        
        while True:
            try:
                print(f"\n{Fore.YELLOW}正在扫描 {len(self.symbols)} 个交易对...{Style.RESET_ALL}")
                
                # Get indicators for all symbols concurrently
                tasks = [self.get_latest_indicators(symbol) for symbol in self.symbols]
                indicators_results = await asyncio.gather(*tasks, return_exceptions=True)
                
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
                self.print_summary(all_signals)
                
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

async def main():
    """Main function"""
    
    # Default symbols to monitor (major cryptos)
    default_symbols = [
        'BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'XRP/USDT', 'ADA/USDT',
        'DOGE/USDT', 'MATIC/USDT', 'SOL/USDT', 'DOT/USDT', 'AVAX/USDT',
        'LINK/USDT', 'UNI/USDT', 'LTC/USDT', 'ALGO/USDT', 'VET/USDT'
    ]
    
    print(f"{Fore.GREEN}启动实时买卖信号监控器{Style.RESET_ALL}")
    print(f"监控币种: {', '.join(default_symbols)}")
    print(f"时间框架: 15分钟")
    print(f"历史数据: 30天")
    print(f"扫描间隔: 30秒")
    print("\n按 Ctrl+C 退出\n")
    
    # Create monitor
    monitor = RealTimeSignalMonitor(
        symbols=default_symbols,
        timeframe='15m',
        lookback_days=30
    )
    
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