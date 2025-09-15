#!/usr/bin/env python3
"""
合约交易示例脚本
演示如何使用fast_scanner进行自动化合约交易
"""

import asyncio
import logging
from fast_scanner import FastScanner

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def main():
    """主函数 - 演示合约交易功能"""

    # 配置参数
    DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=68013d418c0cc183e180208be28f45746f88f41844f6b84fd1e558c1d95b665f"
    DINGTALK_SECRET = "SEC94bb15b69f4c9a45f2d57fa639d46d5eedd77cb6f7b7faa3790c712a7ad666de"

    # 从config.py加载API密钥
    try:
        from config import BN_API_KEY, BN_API_SECRET
        api_key = BN_API_KEY
        api_secret = BN_API_SECRET
        logger.info("✅ 从config.py加载API密钥")
    except ImportError:
        logger.error("❌ 无法从config.py加载API密钥")
        return

    logger.info("🚀 启动合约交易示例...")
    logger.info("⚠️ 交易参数: 20倍杠杆, 100U仓位, 实盘交易")

    # 创建扫描器并启用交易功能
    async with FastScanner(
        dingtalk_webhook=DINGTALK_WEBHOOK,
        dingtalk_secret=DINGTALK_SECRET,
        enable_trading=True,  # 启用合约交易
        api_key=api_key,
        api_secret=api_secret
    ) as scanner:

        # 设置扫描间隔
        scanner.scan_interval = 60  # 每60秒扫描一次

        logger.info("📊 开始监控信号并自动执行交易...")
        logger.info("⚡ 触发条件: STRONG_BUY/BUY信号 且 timing_indicator > 1.0")
        logger.info("💰 交易设置: 20x杠杆, 100U仓位, 3%止损, 8%止盈")
        logger.info("🔔 开仓通知: 钉钉群聊")
        logger.info("📈 信号通知: 默认通道")

        try:
            # 执行单次扫描测试
            logger.info("\n=== 执行测试扫描 ===")
            result = await scanner.run_single_scan()
            logger.info(f"测试扫描完成: {result['successful_count']}/{result['total_symbols']} 成功")

            # 启动持续监控
            logger.info("\n=== 启动持续监控 ===")
            await scanner.run_continuous()

        except KeyboardInterrupt:
            logger.info("用户中断，正在关闭...")
        except Exception as e:
            logger.error(f"运行异常: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("           TET自动化合约交易示例")
    print("=" * 60)
    print("功能:")
    print("  - 实时监控信号")
    print("  - 自动开仓 (20x杠杆, 100U)")
    print("  - 智能风控 (3%止损, 8%止盈)")
    print("  - 钉钉通知 (开仓/平仓)")
    print("  - 挂单优化 (减少手续费)")
    print("=" * 60)
    print("⚠️ 注意: 这是实盘交易，会使用真实资金!")
    print("=" * 60)

    # 确认启动
    confirm = input("确认启动自动交易? (输入 'YES' 继续): ")
    if confirm != 'YES':
        print("已取消启动")
        exit(0)

    asyncio.run(main())