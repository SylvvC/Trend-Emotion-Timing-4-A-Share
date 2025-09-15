#!/usr/bin/env python3
"""
合约交易测试脚本
用于测试交易功能是否正常工作，只会执行一次开仓操作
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

async def test_trading():
    """执行交易测试"""

    # 从config.py加载API密钥
    try:
        from config import BN_API_KEY, BN_API_SECRET
        api_key = BN_API_KEY
        api_secret = BN_API_SECRET
        logger.info("✅ 从config.py加载API密钥")
    except ImportError:
        logger.error("❌ 无法从config.py加载API密钥")
        return

    print("=" * 60)
    print("           合约交易功能测试")
    print("=" * 60)
    print("🧪 测试模式说明:")
    print("  - 只会执行一次开仓操作")
    print("  - 选择第一个符合条件的标的")
    print("  - 降低开仓条件便于测试")
    print("  - 真实开仓: 20x杠杆, 100U仓位")
    print("  - 开仓条件: BUY/STRONG_BUY + timing > 1.1")
    print("=" * 60)
    print("⚠️ 注意: 这是真实交易，会使用真实资金!")
    print("=" * 60)

    # 确认测试
    confirm = input("确认执行测试交易? (输入 'YES' 继续): ")
    if confirm != 'YES':
        print("已取消测试")
        return

    logger.info("🧪 启动交易测试模式...")

    # 钉钉配置
    DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=68013d418c0cc183e180208be28f45746f88f41844f6b84fd1e558c1d95b665f"
    DINGTALK_SECRET = "SEC94bb15b69f4c9a45f2d57fa639d46d5eedd77cb6f7b7faa3790c712a7ad666de"

    async with FastScanner(
        dingtalk_webhook=DINGTALK_WEBHOOK,
        dingtalk_secret=DINGTALK_SECRET,
        test_trading=True,  # 启用测试交易模式
        api_key=api_key,
        api_secret=api_secret
    ) as scanner:

        try:
            logger.info("📊 开始扫描寻找可测试的标的...")

            # 执行单次扫描
            result = await scanner.run_single_scan()

            if scanner.test_trade_executed:
                logger.info("🎉 测试交易已执行完成!")
                logger.info("📱 请检查钉钉群聊是否收到开仓通知")
                logger.info("📋 查看 active_positions.json 确认持仓")
            else:
                logger.warning("⚠️ 未找到符合测试条件的标的")
                logger.info("ℹ️ 测试条件: BUY/STRONG_BUY 信号且 timing > 1.1 (不依赖通知条件)")
                logger.info("💡 建议: 等待市场信号或降低测试条件")

            logger.info(f"扫描结果: {result['successful_count']}/{result['total_symbols']} 成功")

        except Exception as e:
            logger.error(f"测试过程异常: {e}")

if __name__ == "__main__":
    asyncio.run(test_trading())