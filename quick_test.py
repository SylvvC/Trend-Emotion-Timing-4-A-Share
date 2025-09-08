#!/usr/bin/env python3
"""
快速测试数值稳定性修复
"""

import numpy as np
import sys
import os
import warnings

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

try:
    from technical_indicators import TechnicalIndicators
    print("✅ 成功导入 TechnicalIndicators")
except Exception as e:
    print(f"❌ 导入失败: {e}")
    sys.exit(1)

def test_basic_calculation():
    """基础计算测试"""
    print("\n🧪 测试基础指标计算...")
    
    ti = TechnicalIndicators()
    
    # 创建测试数据 - 足够长的数据
    np.random.seed(42)
    prices = 50000 + np.cumsum(np.random.randn(600) * 100)  # 600个数据点
    
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            print("计算趋势得分...")
            trend_score = ti.calculate_trend_score(prices)
            
            print("计算情绪指数...")
            emotion_index = ti.calculate_emotion_index(prices, prices, prices)
            
            # 检查警告
            overflow_warnings = [warning for warning in w 
                               if "overflow" in str(warning.message).lower()]
            empty_slice_warnings = [warning for warning in w 
                                  if "empty slice" in str(warning.message).lower()]
            
            print(f"溢出警告: {len(overflow_warnings)}")
            print(f"空切片警告: {len(empty_slice_warnings)}")
            
            # 检查结果
            valid_trend = np.sum(~np.isnan(trend_score))
            valid_emotion = np.sum(~np.isnan(emotion_index))
            
            print(f"有效趋势值: {valid_trend}/{len(trend_score)}")
            print(f"有效情绪值: {valid_emotion}/{len(emotion_index)}")
            
            if valid_trend > 0 and valid_emotion > 0:
                print("✅ 基础计算测试通过")
                return True
            else:
                print("❌ 没有有效的计算结果")
                return False
                
    except Exception as e:
        print(f"❌ 计算错误: {e}")
        return False

def test_insufficient_data():
    """数据不足测试"""
    print("\n🧪 测试数据不足处理...")
    
    ti = TechnicalIndicators()
    
    # 创建不足的数据
    short_prices = np.array([100, 101, 102, 103, 104])  # 只有5个数据点
    
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            trend_score = ti.calculate_trend_score(short_prices)
            emotion_index = ti.calculate_emotion_index(short_prices, short_prices, short_prices)
            
            # 应该全是NaN
            if np.all(np.isnan(trend_score)) and np.all(np.isnan(emotion_index)):
                print("✅ 数据不足处理正确")
                return True
            else:
                print("❌ 数据不足处理有问题")
                return False
                
    except Exception as e:
        print(f"❌ 数据不足测试错误: {e}")
        return False

def main():
    print("🔧 快速数值稳定性测试")
    print("=" * 40)
    
    test1 = test_basic_calculation()
    test2 = test_insufficient_data()
    
    if test1 and test2:
        print("\n✅ 所有测试通过！")
        return 0
    else:
        print("\n❌ 部分测试失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())