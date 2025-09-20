#!/usr/bin/env python3
"""
测试TET情绪稳定性过滤功能
验证在高转折率情况下是否正确返回HOLD信号
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from fast_scanner import FastScanner

def test_tet_emotion_filter():
    """测试TET情绪稳定性过滤"""

    # 创建FastScanner实例
    scanner = FastScanner()

    print("=== TET情绪稳定性过滤测试 ===\n")

    # 测试不同转折率下的信号生成
    test_cases = [
        {
            "emotion_change_rate": 0.15,  # 15% - 正常水平
            "anchored_trend": 0.6,        # 强上涨趋势
            "emotion_index": -0.6,        # 超卖
            "trend_score": 0.4,           # 确认趋势
            "timing_value": 1.2,          # 强买入信号
            "expected": "BUY/STRONG_BUY"  # 预期应该有买入信号
        },
        {
            "emotion_change_rate": 0.6,   # 60% - 高转折率（问题情况）
            "anchored_trend": 0.6,        # 强上涨趋势
            "emotion_index": -0.6,        # 超卖
            "trend_score": 0.4,           # 确认趋势
            "timing_value": 1.2,          # 强买入信号
            "expected": "HOLD"            # 预期应该被过滤为HOLD
        },
        {
            "emotion_change_rate": 0.3,   # 30% - 中等转折率
            "anchored_trend": 0.6,        # 强上涨趋势
            "emotion_index": -0.6,        # 超卖
            "trend_score": 0.4,           # 确认趋势
            "timing_value": 1.2,          # 强买入信号
            "expected": "BUY/STRONG_BUY"  # 预期应该有买入信号
        },
        {
            "emotion_change_rate": 0.45,  # 45% - 超过40%阈值
            "anchored_trend": -0.6,       # 强下跌趋势
            "emotion_index": 0.6,         # 超买
            "trend_score": -0.4,          # 确认下跌
            "timing_value": -1.2,         # 强卖出信号
            "expected": "HOLD"            # 预期应该被过滤为HOLD
        }
    ]

    for i, case in enumerate(test_cases, 1):
        print(f"测试用例 {i}:")
        print(f"  转折率: {case['emotion_change_rate']:.1%}")
        print(f"  锚定趋势: {case['anchored_trend']:.2f}")
        print(f"  情绪指数: {case['emotion_index']:.2f}")
        print(f"  趋势分数: {case['trend_score']:.2f}")
        print(f"  时机指标: {case['timing_value']:.2f}")
        print(f"  预期结果: {case['expected']}")

        # 调用TET信号判断逻辑
        result = scanner._get_signal_type_tet_logic(
            anchored_trend=case['anchored_trend'],
            emotion_index=case['emotion_index'],
            trend_score=case['trend_score'],
            timing_value=case['timing_value'],
            emotion_change_rate=case['emotion_change_rate']
        )

        print(f"  实际结果: {result}")

        # 验证结果
        if case['expected'] == "HOLD":
            success = result == "HOLD"
        else:
            success = result in ["BUY", "STRONG_BUY", "SELL", "STRONG_SELL"] and result != "HOLD"

        print(f"  测试结果: {'✅ 通过' if success else '❌ 失败'}")
        print()

if __name__ == "__main__":
    test_tet_emotion_filter()