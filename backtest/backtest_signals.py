#!/usr/bin/env python3
"""
TET信号回测验证脚本 - 主启动脚本
验证TET择时信号在历史数据中的表现

Usage:
    python backtest_signals.py --lookback -1 --timeframe 15m --days 30
    python backtest_signals.py --lookback -5 --timeframe 30m --days 45 --symbols defi
"""

import sys
import os
import argparse
import asyncio
import logging
from datetime import datetime
import colorama
from colorama import Fore, Back, Style

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from historical_data_manager import HistoricalDataManager
from signal_backtester import SignalBacktester  
from performance_analyzer import PerformanceAnalyzer
from report_generator import ReportGenerator

# 添加父目录到路径以导入signal_config
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from signal_config import DEFAULT_SYMBOLS, DEFI_SYMBOLS, LAYER1_SYMBOLS

colorama.init()

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backtest_signals.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# 减少第三方库日志输出
logging.getLogger('ccxt').setLevel(logging.WARNING)
logging.getLogger('urllib3').setLevel(logging.WARNING)
logging.getLogger('requests').setLevel(logging.WARNING)
logging.getLogger('matplotlib').setLevel(logging.WARNING)

class BacktestRunner:
    """
    回测运行器 - 协调各个模块执行完整的回测流程
    """
    
    def __init__(self, symbols: list, timeframe: str, lookback_days: int, 
                 lookback_offset: int, batch_size: int = 10):
        """
        初始化回测运行器
        
        Args:
            symbols: 要回测的币种列表
            timeframe: 时间框架
            lookback_days: 回看天数
            lookback_offset: 回看偏移
            batch_size: 批处理大小
        """
        self.symbols = symbols
        self.timeframe = timeframe
        self.lookback_days = lookback_days
        self.lookback_offset = lookback_offset
        self.batch_size = batch_size
        
        # 初始化各个模块
        self.data_manager = HistoricalDataManager(timeframe)
        self.backtester = SignalBacktester()
        self.analyzer = PerformanceAnalyzer()
        self.reporter = ReportGenerator()
        
    async def initialize(self):
        """初始化所有组件"""
        await self.data_manager.initialize()
        logger.info("All components initialized successfully")
    
    async def cleanup(self):
        """清理所有组件"""
        await self.data_manager.cleanup()
        logger.info("All components cleaned up")
    
    def print_start_info(self):
        """打印启动信息"""
        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}🚀 TET信号回测验证系统{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
        
        print(f"{Fore.GREEN}📊 回测参数:{Style.RESET_ALL}")
        print(f"  币种数量: {len(self.symbols)}")
        print(f"  时间框架: {self.timeframe}")
        print(f"  回看天数: {self.lookback_days}天")
        
        if self.lookback_offset == -1:
            print(f"  回看起点: 昨天开始")
        else:
            print(f"  回看起点: {abs(self.lookback_offset)}天前开始")
        
        print(f"{Fore.GREEN}🎯 开仓条件:{Style.RESET_ALL}")
        print(f"  置信度: ≥82% (实盘标准)")
        print(f"  时机指标: >1.66 (实盘标准)")
        
        print(f"{Fore.GREEN}📈 评估时间点:{Style.RESET_ALL}")
        print(f"  5分钟、15分钟、30分钟、1小时、2小时后表现")
        
        print(f"{Fore.GREEN}📁 输出内容:{Style.RESET_ALL}")
        print(f"  控制台详细报告")
        print(f"  plots/目录下的可视化图表")
        print(f"  backtest_signals.log日志文件")
        
        print(f"\n{Fore.YELLOW}⏱️  预计用时: {len(self.symbols) * 0.5:.1f}-{len(self.symbols) * 1.5:.1f}分钟{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}按 Ctrl+C 可随时中断{Style.RESET_ALL}\n")
        
    async def run_backtest(self) -> tuple:
        """
        运行完整的回测流程
        
        Returns:
            (performance_results, overall_stats, backtest_summary)
        """
        try:
            # 第1步: 拉取历史数据
            print(f"{Fore.BLUE}📥 步骤1/4: 拉取历史数据...{Style.RESET_ALL}")
            data_dict = await self.data_manager.fetch_batch_data(
                self.symbols, 
                self.lookback_days, 
                self.lookback_offset,
                batch_size=self.batch_size
            )
            
            # 统计数据获取情况
            successful_data = sum(1 for data in data_dict.values() if data is not None)
            print(f"  ✅ 数据获取: {successful_data}/{len(self.symbols)} 个币种成功")
            
            if successful_data == 0:
                raise Exception("未能获取任何有效的历史数据")
            
            # 第2步: 执行信号回测
            print(f"\n{Fore.BLUE}🔍 步骤2/4: 执行信号回测...{Style.RESET_ALL}")
            backtest_results = await self.backtester.backtest_batch(data_dict)
            backtest_summary = self.backtester.get_backtest_summary(backtest_results)
            
            # 统计信号发现情况
            print(f"  ✅ 信号回测: 发现 {backtest_summary['total_signals']} 个有效信号")
            print(f"  📊 信号分布: 强买 {backtest_summary['signals_by_type'].get('STRONG_BUY', 0)} | "
                  f"强卖 {backtest_summary['signals_by_type'].get('STRONG_SELL', 0)}")
            
            # 第3步: 分析信号表现
            print(f"\n{Fore.BLUE}📊 步骤3/4: 分析信号表现...{Style.RESET_ALL}")
            performance_results = await self.analyzer.analyze_batch_performance(
                backtest_results, data_dict
            )
            overall_stats = self.analyzer.get_overall_statistics(performance_results)
            
            # 统计分析情况
            analyzed_symbols = sum(1 for r in performance_results.values() 
                                 if not r.get('error') and r.get('signal_count', 0) > 0)
            print(f"  ✅ 表现分析: {analyzed_symbols} 个币种有信号表现数据")
            print(f"  ⭐ 平均稳定度: {overall_stats.get('avg_stability_score', 0):.2f}/10")
            
            # 第4步: 生成报告
            print(f"\n{Fore.BLUE}📋 步骤4/4: 生成报告和图表...{Style.RESET_ALL}")
            self.reporter.generate_full_report(
                performance_results, overall_stats, backtest_summary
            )
            
            return performance_results, overall_stats, backtest_summary
            
        except Exception as e:
            logger.error(f"回测流程出错: {e}")
            print(f"{Fore.RED}❌ 回测失败: {e}{Style.RESET_ALL}")
            raise
    
    def print_completion_info(self, performance_results: dict, overall_stats: dict):
        """打印完成信息"""
        print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}✅ TET信号回测验证完成!{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
        
        # 核心统计
        successful_symbols = sum(1 for r in performance_results.values() 
                               if not r.get('error') and r.get('signal_count', 0) > 0)
        total_signals = sum(r.get('signal_count', 0) for r in performance_results.values())
        
        print(f"{Fore.CYAN}📊 核心统计:{Style.RESET_ALL}")
        print(f"  有效币种: {successful_symbols}")
        print(f"  总信号数: {total_signals}")
        print(f"  稳定度评分: {overall_stats.get('avg_stability_score', 0):.2f}/10")
        
        if overall_stats.get('overall_avg_returns'):
            print(f"\n{Fore.CYAN}💰 整体表现:{Style.RESET_ALL}")
            for period, return_val in overall_stats['overall_avg_returns'].items():
                win_rate = overall_stats['overall_win_rates'].get(period, 0)
                color = Fore.GREEN if return_val > 0 else Fore.RED
                print(f"  {period:>4}: {color}{return_val:+6.2f}%{Style.RESET_ALL} "
                      f"(胜率: {win_rate:5.1f}%)")
        
        print(f"\n{Fore.CYAN}📁 输出文件:{Style.RESET_ALL}")
        print(f"  📊 图表: plots/ 目录")
        print(f"  📋 日志: backtest_signals.log")
        
        print(f"\n{Fore.YELLOW}💡 使用建议:{Style.RESET_ALL}")
        print(f"  1. 关注稳定度评分≥7的币种")
        print(f"  2. 结合多个时间段的表现判断")
        print(f"  3. 考虑最大回撤风险")
        print(f"  4. 实际交易需考虑滑点和手续费")

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description='TET信号回测验证 - 验证择时信号在历史数据中的表现',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python backtest_signals.py --lookback -1 --timeframe 15m --days 30
  python backtest_signals.py --lookback -5 --timeframe 30m --days 45 --symbols defi
  python backtest_signals.py --lookback -10 --timeframe 1h --days 60 --symbols layer1
        """
    )
    
    parser.add_argument('--lookback', type=int, default=-1,
                       help='回看起点偏移天数 (默认-1: 从昨天开始)')
    parser.add_argument('--timeframe', default='15m', 
                       choices=['5m', '15m', '30m', '1h', '4h'],
                       help='K线时间框架 (默认: 15m)')
    parser.add_argument('--days', type=int, default=30,
                       help='历史数据回看天数 (默认: 30)')
    parser.add_argument('--symbols', choices=['default', 'defi', 'layer1'], 
                       default='default', help='选择币种组合 (默认: default)')
    parser.add_argument('--batch-size', type=int, default=10,
                       help='批处理大小 (默认: 10)')
    parser.add_argument('--clear-cache', action='store_true',
                       help='清理Redis缓存后重新拉取数据')
    
    args = parser.parse_args()
    
    # 选择币种组合
    if args.symbols == 'defi':
        symbols = DEFI_SYMBOLS
        group_name = "DeFi币种"
    elif args.symbols == 'layer1':
        symbols = LAYER1_SYMBOLS
        group_name = "Layer1币种"
    else:
        symbols = DEFAULT_SYMBOLS
        group_name = "主流币种"
    
    # 创建回测运行器
    runner = BacktestRunner(
        symbols=symbols,
        timeframe=args.timeframe,
        lookback_days=args.days,
        lookback_offset=args.lookback,
        batch_size=args.batch_size
    )
    
    # 打印启动信息
    runner.print_start_info()
    print(f"{Fore.GREEN}📋 币种组合: {group_name} ({len(symbols)}个){Style.RESET_ALL}")
    
    await runner.initialize()
    
    try:
        # 清理缓存 (如果指定)
        if args.clear_cache:
            print(f"{Fore.YELLOW}🧹 清理缓存数据...{Style.RESET_ALL}")
            await runner.data_manager.clear_cache()
        
        # 运行回测
        performance_results, overall_stats, backtest_summary = await runner.run_backtest()
        
        # 打印完成信息
        runner.print_completion_info(performance_results, overall_stats)
        
        return 0
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}用户中断，正在清理...{Style.RESET_ALL}")
        return 1
    except Exception as e:
        print(f"\n{Fore.RED}回测失败: {e}{Style.RESET_ALL}")
        logger.error(f"Fatal error: {e}")
        return 1
    finally:
        await runner.cleanup()

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        print(f"{Fore.RED}系统错误: {e}{Style.RESET_ALL}")
        sys.exit(1)