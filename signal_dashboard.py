"""
Signal Dashboard for TET Framework
信号展示面板 - 纯显示，按照real_time_signals.py的显示逻辑
数据由其他脚本提供，本脚本只负责显示
"""

import asyncio
import json
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sys
import os
import time
import colorama
from colorama import Fore, Back, Style
import pytz

# 添加src路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor

colorama.init()

# 配置日志
logging.basicConfig(
    level=logging.INFO,  # 临时设为INFO以查看调试信息
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SignalDashboard:
    """信号展示面板 - 纯显示，严格按照real_time_signals.py的显示格式"""
    
    def __init__(self):
        self.data_processor = None
        self.refresh_interval = 10
        self.is_running = False
        
        # 信号阈值 - 与real_time_signals.py一致
        self.strong_buy_threshold = 1.0
        self.strong_sell_threshold = -1.0
        
        # 数据有效性检查参数
        self.max_data_age_minutes = 10  # 10分钟内的数据才认为有效
        self.min_fresh_signals = 3      # 至少需要3个有效信号才显示榜单
        
    async def __aenter__(self):
        self.data_processor = CryptoDataProcessor()
        await self.data_processor.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.data_processor:
            await self.data_processor.cleanup()
    
    def _get_signal_redis_key(self, symbol: str) -> str:
        """获取信号数据Redis键名"""
        return f"tet:signal:{symbol.replace('/', '_')}"
    
    async def check_scanner_health(self) -> Dict:
        """检查扫描服务的健康状态"""
        try:
            # 检查最近的扫描活动
            all_symbols = await self.data_processor.redis_client.zrange(
                "tet:leaderboard:all", 0, -1
            )
            
            if not all_symbols:
                return {
                    "status": "no_data",
                    "message": "未找到任何信号数据",
                    "fresh_count": 0,
                    "total_count": 0
                }
            
            # 检查有效（新鲜）信号数量
            fresh_signals = 0
            total_signals = len(all_symbols)
            oldest_data_minutes = 0
            
            for symbol_bytes in all_symbols:
                symbol = symbol_bytes.decode('utf-8')
                signal_data = await self.load_signal_data(symbol)
                
                if signal_data:
                    fresh_signals += 1
                else:
                    # 获取过期信号的年龄
                    try:
                        redis_key = self._get_signal_redis_key(symbol)
                        cached_data = await self.data_processor.redis_client.get(redis_key)
                        if cached_data:
                            data = json.loads(cached_data)
                            calculated_at = datetime.fromisoformat(data['calculated_at'])
                            age_minutes = (datetime.now() - calculated_at).total_seconds() / 60
                            oldest_data_minutes = max(oldest_data_minutes, age_minutes)
                    except Exception:
                        pass
            
            # 判断健康状态
            if fresh_signals >= self.min_fresh_signals:
                status = "healthy"
                message = f"扫描服务正常运行"
            elif fresh_signals > 0:
                status = "degraded"
                message = f"扫描服务运行异常，仅有{fresh_signals}个有效信号"
            else:
                status = "unhealthy"
                if oldest_data_minutes > 0:
                    message = f"扫描服务可能已停止，最旧数据已{oldest_data_minutes:.1f}分钟"
                else:
                    message = "扫描服务未运行或数据已清空"
            
            return {
                "status": status,
                "message": message,
                "fresh_count": fresh_signals,
                "total_count": total_signals,
                "oldest_data_minutes": oldest_data_minutes
            }
            
        except Exception as e:
            logger.error(f"检查扫描服务健康状态失败: {e}")
            return {
                "status": "error",
                "message": f"健康检查失败: {e}",
                "fresh_count": 0,
                "total_count": 0
            }
    
    async def load_all_signals(self) -> List[Dict]:
        """从Redis加载所有交易对的信号数据"""
        try:
            # 从排行榜获取所有符号
            all_symbols = await self.data_processor.redis_client.zrange(
                "tet:leaderboard:all", 0, -1
            )
            
            if not all_symbols:
                return []
            
            signals = []
            for symbol_bytes in all_symbols:
                symbol = symbol_bytes.decode('utf-8')
                
                # 加载信号详情
                signal_data = await self.load_signal_data(symbol)
                if signal_data:
                    # 转换为real_time_signals.py的信号格式
                    converted_signal = self.convert_to_display_format(signal_data)
                    if converted_signal:
                        signals.append(converted_signal)
            
            return signals
            
        except Exception as e:
            logger.error(f"加载信号数据失败: {e}")
            return []
    
    async def load_signal_data(self, symbol: str) -> Optional[Dict]:
        """加载单个交易对的信号数据"""
        try:
            redis_key = self._get_signal_redis_key(symbol)
            cached_data = await self.data_processor.redis_client.get(redis_key)
            
            if not cached_data:
                return None
            
            signal_data = json.loads(cached_data)
            
            # 检查数据是否过期（超过设定的分钟数）
            calculated_at = datetime.fromisoformat(signal_data['calculated_at'])
            age_minutes = (datetime.now() - calculated_at).total_seconds() / 60
            
            if age_minutes > self.max_data_age_minutes:
                logger.debug(f"{symbol}: 数据过期({age_minutes:.1f}分钟)")
                return None
            
            return signal_data
            
        except Exception as e:
            logger.error(f"加载{symbol}信号数据失败: {e}")
            return None
    
    def convert_to_display_format(self, signal_data: Dict) -> Optional[Dict]:
        """将信号数据转换为real_time_signals.py的显示格式"""
        try:
            timing = signal_data['timing_indicator']
            
            # 使用与real_time_signals.py完全一致的信号分级逻辑
            if timing > self.strong_buy_threshold:  # 1.0
                if timing > 1.6:  # 改为1.6，与原脚本一致
                    signal_type = 'STRONG_BUY'
                    color = Fore.GREEN + Back.BLACK
                    urgency = 'HIGH'
                else:
                    signal_type = 'BUY'
                    color = Fore.LIGHTGREEN_EX
                    urgency = 'MEDIUM'
            elif timing < self.strong_sell_threshold:  # -1.0
                if timing < -1.6:  # 改为-1.6，与原脚本一致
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
            
            # 计算置信度 - 与real_time_signals.py完全一致
            confidence = min(abs(timing) / 2.0, 1.0) * 100
            
            # 从Redis数据中获取现成的解释（由fast_scanner计算）
            explanation = signal_data.get('explanation', self.generate_explanation(timing, 
                signal_data.get('anchored_trend', 0), signal_data.get('emotion_index', 0), signal_type))
            
            # 从Redis数据中获取现成的置信度（由fast_scanner计算）
            confidence = signal_data.get('confidence', confidence)
            
            price = signal_data.get('price', 0)
            
            if not price or price == 0:
                logger.warning(f"价格数据缺失 {signal_data['symbol']}: {price}")
                price = 0
            
            return {
                'symbol': signal_data['symbol'],
                'signal_type': signal_type,
                'timing_value': timing,
                'trend_value': signal_data.get('anchored_trend', 0),
                'emotion_value': signal_data.get('emotion_index', 0),
                'confidence': confidence,
                'urgency': urgency,
                'color': color,
                'explanation': explanation,
                'price': price,
                'timestamp': signal_data['calculated_at']
            }
            
        except Exception as e:
            logger.error(f"转换信号格式失败: {e}")
            return None
    
    def generate_explanation(self, timing: float, trend: float, emotion: float, signal_type: str) -> str:
        """生成解释说明 - 与real_time_signals.py完全一致"""
        trend_desc = "uptrend" if trend > 0.3 else "downtrend" if trend < -0.3 else "sideways"
        emotion_desc = "overbought" if emotion > 0.3 else "oversold" if emotion < -0.3 else "neutral"
        
        if signal_type in ['STRONG_BUY', 'BUY']:
            return f"买入信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        elif signal_type in ['STRONG_SELL', 'SELL']:
            return f"卖出信号: {trend_desc}趋势 + {emotion_desc}情绪 → 时机指标: {timing:.3f}"
        else:
            return f"持有: 时机指标{timing:.3f}，信号不够强"
    
    def print_signal(self, symbol: str, signal: Dict, is_new: bool = False):
        """打印信号 - 严格按照real_time_signals.py的print_signal格式"""
        color = signal['color']
        
        # 转换为东八区时间 - 修复时区转换问题
        try:
            # signal['timestamp'] 是字符串格式的时间戳
            if isinstance(signal['timestamp'], str):
                # 假设输入的时间戳是本地时间（已经是北京时间）
                local_time = datetime.fromisoformat(signal['timestamp'])
                # 如果没有时区信息，认为是本地时间（北京时间）
                if local_time.tzinfo is None:
                    beijing_tz = pytz.timezone('Asia/Shanghai') 
                    beijing_time = beijing_tz.localize(local_time)
                else:
                    beijing_tz = pytz.timezone('Asia/Shanghai')
                    beijing_time = local_time.astimezone(beijing_tz)
            else:
                utc_time = pd.to_datetime(signal['timestamp'])
                beijing_tz = pytz.timezone('Asia/Shanghai')
                if utc_time.tzinfo is None:
                    beijing_time = beijing_tz.localize(utc_time)
                else:
                    beijing_time = utc_time.astimezone(beijing_tz)
                    
            timestamp = beijing_time.strftime('%H:%M:%S')
        except Exception as e:
            logger.warning(f"时间戳转换失败: {signal['timestamp']}, 错误: {e}")
            # fallback: 直接使用当前时间
            timestamp = datetime.now().strftime('%H:%M:%S')
        
        # 状态指示符
        status = "🆕 NEW" if is_new else "    "
        
        # 与real_time_signals.py完全一致的格式，价格精确到6位小数
        print(f"{status} {color}{signal['signal_type']:12}{Style.RESET_ALL} "
              f"{symbol:12} ${signal['price']:8.6f} "
              f"时机:{signal['timing_value']:6.3f} "
              f"信心:{signal['confidence']:5.1f}% "
              f"[{timestamp}]")
        
        # 显示高优先级信号的解释 - 与real_time_signals.py逻辑一致
        if is_new and signal['urgency'] == 'HIGH':
            print(f"     {Fore.CYAN}>>> {signal['explanation']}{Style.RESET_ALL}")
    
    def clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    async def display_dashboard(self):
        """显示主面板 - 严格按照real_time_signals.py的print_summary格式"""
        try:
            # 清屏
            self.clear_screen()
            
            # 头部信息 - 与real_time_signals.py格式完全一致
            print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}实时买卖信号监控 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}时间框架: 15m | 回看期: 30天{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
            
            # 检查扫描服务健康状态
            health_status = await self.check_scanner_health()
            
            # 显示服务状态
            if health_status["status"] == "healthy":
                status_color = Fore.GREEN
                status_icon = "✅"
            elif health_status["status"] == "degraded":
                status_color = Fore.YELLOW
                status_icon = "⚠️"
            else:
                status_color = Fore.RED
                status_icon = "❌"
            
            print(f"{status_icon} {status_color}扫描服务状态: {health_status['message']}{Style.RESET_ALL}")
            print(f"   有效信号: {health_status['fresh_count']}/{health_status['total_count']} (数据有效期: {self.max_data_age_minutes}分钟)")
            
            # 如果数据不健康，不显示榜单
            if health_status["status"] in ["no_data", "unhealthy", "error"]:
                print(f"\n{Fore.RED}🚫 数据不可靠，暂不显示信号榜单{Style.RESET_ALL}")
                print("   请检查以下服务是否正常运行:")
                print("   1. real_time_data_updater.py (数据更新服务)")
                print("   2. fast_scanner.py (快速扫描服务)")
                print(f"\n{Fore.CYAN}等待下次扫描... ({self.refresh_interval}秒后刷新){Style.RESET_ALL}")
                return
            
            # 如果服务降级，显示警告但仍显示数据
            if health_status["status"] == "degraded":
                print(f"{Fore.YELLOW}⚠️  服务运行异常，显示数据可能不完整{Style.RESET_ALL}")
            
            print()  # 空行分隔
            
            # 加载所有信号数据
            all_signals_list = await self.load_all_signals()
            
            if not all_signals_list:
                print(f"{Fore.RED}❌ 无法加载信号数据{Style.RESET_ALL}")
                print(f"\n{Fore.CYAN}等待下次扫描... ({self.refresh_interval}秒后刷新){Style.RESET_ALL}")
                return
            
            # 转换为字典格式
            all_signals = {signal['symbol']: signal for signal in all_signals_list}
            
            # 统计信号 - 与real_time_signals.py逻辑完全一致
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
            
            # 按时机指标排序 - 与real_time_signals.py逻辑完全一致
            valid_signals = [(k, v) for k, v in all_signals.items() if v is not None]
            valid_signals.sort(key=lambda x: x[1]['timing_value'], reverse=True)
            
            # 显示信号 - 与real_time_signals.py的格式完全一致
            for symbol, signal in valid_signals:
                self.print_signal(symbol, signal, is_new=False)
            
            print(f"\n{Fore.CYAN}等待下次扫描... ({self.refresh_interval}秒后刷新){Style.RESET_ALL}")
            
        except Exception as e:
            logger.error(f"显示面板失败: {e}")
            print(f"❌ 显示错误: {e}")
            print(f"\n{Fore.CYAN}等待下次扫描... ({self.refresh_interval}秒后刷新){Style.RESET_ALL}")
    
    async def display_detailed_view(self, symbol: str):
        """显示单个交易对的详细信息"""
        try:
            print(f"{Fore.YELLOW}正在获取 {symbol} 的详细数据...{Style.RESET_ALL}")
            
            signal_data = await self.load_signal_data(symbol)
            if not signal_data:
                print(f"❌ 未找到 {symbol} 的信号数据")
                return
            
            signal = self.convert_to_display_format(signal_data)
            if not signal:
                print(f"❌ {symbol} 信号数据格式错误")
                return
            
            self.clear_screen()
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.CYAN}📊 {symbol} 详细信号分析{Style.RESET_ALL}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            
            # 显示信号信息 - 与real_time_signals.py格式一致
            self.print_signal(symbol, signal)
            print()
            
            print(f"详细指标:")
            print(f"  时机指标 (Timing): {signal['timing_value']:.6f}")
            print(f"  锚定趋势 (Anchored Trend): {signal['trend_value']:.6f}")
            print(f"  情绪指数 (Emotion Index): {signal['emotion_value']:.6f}")
            print(f"  置信度: {signal['confidence']:.1f}%")
            print(f"  紧急程度: {signal['urgency']}")
            print()
            
            print(f"解释: {signal['explanation']}")
            print()
            
            print(f"数据信息:")
            print(f"  数据点数: {signal_data.get('data_points', 'N/A')}")
            print(f"  最新价格: ${signal['price']:.6f}")
            print(f"  数据时间: {signal['timestamp']}")
            print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
            
        except Exception as e:
            logger.error(f"显示详细视图失败: {e}")
            print(f"❌ 显示错误: {e}")
    
    async def run_dashboard(self):
        """运行实时面板"""
        self.is_running = True
        
        try:
            while self.is_running:
                await self.display_dashboard()
                
                # 等待刷新间隔
                await asyncio.sleep(self.refresh_interval)
                
        except KeyboardInterrupt:
            print(f"\n{Fore.YELLOW}用户中断，正在退出...{Style.RESET_ALL}")
            self.is_running = False
        except Exception as e:
            logger.error(f"面板运行出错: {e}")
            print(f"❌ 面板错误: {e}")
    
    async def run_interactive_mode(self):
        """运行交互模式"""
        print(f"{Fore.GREEN}🎯 TET信号面板 - 交互模式{Style.RESET_ALL}")
        print("命令: dashboard, detail <symbol>, quit")
        
        while True:
            try:
                command = input(f"\n{Fore.CYAN}请输入命令: {Style.RESET_ALL}").strip().lower()
                
                if command == "quit" or command == "q":
                    break
                elif command == "dashboard" or command == "d":
                    await self.display_dashboard()
                elif command.startswith("detail "):
                    symbol = command.split(" ", 1)[1].upper()
                    if "/" not in symbol:
                        symbol += "/USDT"
                    await self.display_detailed_view(symbol)
                else:
                    print("❌ 未知命令。使用: dashboard, detail <symbol>, quit")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ 命令执行错误: {e}")
        
        print(f"{Fore.GREEN}👋 交互模式已退出{Style.RESET_ALL}")
    
    def stop(self):
        """停止面板"""
        self.is_running = False

async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TET信号展示面板 - 纯显示模式')
    parser.add_argument('--mode', choices=['dashboard', 'interactive', 'detail'], 
                       default='dashboard', help='运行模式')
    parser.add_argument('--symbol', type=str, help='查看详情的交易对（仅用于detail模式）')
    parser.add_argument('--interval', type=int, default=10, help='刷新间隔（秒）')
    
    args = parser.parse_args()
    
    print(f"{Fore.GREEN}🚀 启动TET信号展示面板...{Style.RESET_ALL}")
    print(f"纯显示模式 - 数据由快速扫描服务提供")
    print(f"显示格式严格遵照 real_time_signals.py")
    
    async with SignalDashboard() as dashboard:
        if args.interval != 10:
            dashboard.refresh_interval = args.interval
        
        try:
            if args.mode == 'dashboard':
                await dashboard.run_dashboard()
            elif args.mode == 'interactive':
                await dashboard.run_interactive_mode()
            elif args.mode == 'detail':
                if not args.symbol:
                    print("❌ detail模式需要指定--symbol参数")
                    return
                await dashboard.display_detailed_view(args.symbol.upper())
            
        except KeyboardInterrupt:
            print(f"\n{Fore.GREEN}👋 用户中断，正在退出...{Style.RESET_ALL}")

if __name__ == "__main__":
    asyncio.run(main())