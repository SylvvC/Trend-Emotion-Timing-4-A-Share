import sys
sys.path.insert(0, "core")
import asyncio
from core.trend_emotion_framework import TrendEmotionTimingFramework

async def main():
    fw = TrendEmotionTimingFramework()
    await fw.initialize()
    try:
        result = await fw.analyze_symbol(
            symbol="300750",   # 宁德时代 CATL — 需要 900 天日线数据使 trend_score 有效
            days=900,
        )
        print("=== 结果 ===")
        for k, v in result.items():
            print(f"{k}: {v}")
    finally:
        await fw.cleanup()

asyncio.run(main())
