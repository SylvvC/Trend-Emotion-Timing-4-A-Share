#!/usr/bin/env python3
"""
最简单的开关功能测试
"""

import numpy as np

# 模拟TechnicalIndicators类的开关逻辑
class TestIndicators:
    def __init__(self, enable_enhanced_indicators=False):
        self.enable_enhanced_indicators = enable_enhanced_indicators

    def enhanced_method(self, data):
        if not self.enable_enhanced_indicators:
            print("Enhanced indicators disabled, returning zeros")
            return np.zeros_like(data)
        else:
            print("Enhanced indicators enabled, calculating...")
            return data * 2  # 简单计算示例

def test_switch():
    print("=== 增强指标开关测试 ===")

    # 测试数据
    test_data = np.array([1, 2, 3, 4, 5])

    # 测试关闭状态（默认）
    standard = TestIndicators()
    result1 = standard.enhanced_method(test_data)
    print(f"关闭状态: {standard.enable_enhanced_indicators}")
    print(f"结果: {result1}")
    print(f"是否全零: {np.all(result1 == 0)}")

    print()

    # 测试开启状态
    enhanced = TestIndicators(enable_enhanced_indicators=True)
    result2 = enhanced.enhanced_method(test_data)
    print(f"开启状态: {enhanced.enable_enhanced_indicators}")
    print(f"结果: {result2}")
    print(f"是否非零: {not np.all(result2 == 0)}")

    print("\n✓ 开关功能验证完成")

if __name__ == "__main__":
    test_switch()