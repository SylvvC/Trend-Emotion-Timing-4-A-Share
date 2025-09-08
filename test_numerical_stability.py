#!/usr/bin/env python3
"""
Test script for numerical stability fixes
"""

import numpy as np
import sys
import os
import warnings

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from technical_indicators import TechnicalIndicators

def test_extreme_values():
    """Test with extreme price values that could cause overflow"""
    print("测试极端价值...")
    
    ti = TechnicalIndicators()
    
    # Test with very large prices (like some cryptocurrencies)
    large_prices = np.array([50000.0, 51000.0, 52000.0, 53000.0, 54000.0] * 200)
    
    # Test with very small prices
    small_prices = np.array([0.0001, 0.0002, 0.0003, 0.0004, 0.0005] * 200)
    
    # Test with mixed extreme values
    mixed_prices = np.concatenate([large_prices, small_prices])
    
    test_cases = [
        ("大价值", large_prices),
        ("小价值", small_prices),
        ("混合价值", mixed_prices)
    ]
    
    for name, prices in test_cases:
        print(f"\n测试 {name}:")
        try:
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                
                trend_score = ti.calculate_trend_score(prices)
                emotion_index = ti.calculate_emotion_index(prices, prices, prices)
                
                # Check for warnings
                overflow_warnings = [warning for warning in w 
                                   if "overflow" in str(warning.message).lower()]
                
                if overflow_warnings:
                    print(f"  ⚠️  仍有 {len(overflow_warnings)} 个溢出警告")
                else:
                    print(f"  ✅ 无溢出警告")
                
                # Check results
                valid_trend = np.sum(~np.isnan(trend_score))
                valid_emotion = np.sum(~np.isnan(emotion_index))
                
                print(f"  趋势得分: {valid_trend}/{len(trend_score)} 个有效值")
                print(f"  情绪指数: {valid_emotion}/{len(emotion_index)} 个有效值")
                
        except Exception as e:
            print(f"  ❌ 错误: {e}")

def test_nan_handling():
    """Test with NaN values in price data"""
    print("\n测试NaN值处理...")
    
    ti = TechnicalIndicators()
    
    # Create price data with NaN values
    prices = np.array([100.0, 101.0, np.nan, 103.0, 104.0, np.nan, 106.0] * 50)
    
    try:
        trend_score = ti.calculate_trend_score(prices)
        emotion_index = ti.calculate_emotion_index(prices, prices, prices)
        
        print(f"✅ NaN处理测试通过")
        print(f"  输入: {np.sum(np.isnan(prices))} 个NaN值")
        print(f"  趋势输出: {np.sum(np.isnan(trend_score))} 个NaN值")
        print(f"  情绪输出: {np.sum(np.isnan(emotion_index))} 个NaN值")
        
    except Exception as e:
        print(f"❌ NaN处理错误: {e}")

def test_zero_variance():
    """Test with zero variance data"""
    print("\n测试零方差数据...")
    
    ti = TechnicalIndicators()
    
    # Constant prices (zero variance)
    constant_prices = np.full(500, 100.0)
    
    try:
        trend_score = ti.calculate_trend_score(constant_prices)
        emotion_index = ti.calculate_emotion_index(constant_prices, constant_prices, constant_prices)
        
        print(f"✅ 零方差测试通过")
        print(f"  趋势得分范围: {np.nanmin(trend_score):.6f} ~ {np.nanmax(trend_score):.6f}")
        print(f"  情绪指数范围: {np.nanmin(emotion_index):.6f} ~ {np.nanmax(emotion_index):.6f}")
        
    except Exception as e:
        print(f"❌ 零方差错误: {e}")

def test_realistic_crypto_data():
    """Test with realistic cryptocurrency price patterns"""
    print("\n测试真实加密货币数据模式...")
    
    ti = TechnicalIndicators()
    
    # Simulate realistic crypto price movement
    np.random.seed(42)
    base_price = 50000.0
    returns = np.random.randn(1000) * 0.05  # 5% daily volatility
    prices = base_price * np.exp(np.cumsum(returns))
    
    # Add some extreme movements (flash crashes, pumps)
    crash_indices = [200, 400, 600]
    pump_indices = [300, 500, 700]
    
    for idx in crash_indices:
        prices[idx:idx+5] *= 0.7  # 30% crash
    
    for idx in pump_indices:
        prices[idx:idx+3] *= 1.5  # 50% pump
    
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            
            trend_score = ti.calculate_trend_score(prices)
            emotion_index = ti.calculate_emotion_index(prices * 1.02, prices * 0.98, prices)
            
            overflow_warnings = [warning for warning in w 
                               if "overflow" in str(warning.message).lower()]
            
            if overflow_warnings:
                print(f"⚠️  {len(overflow_warnings)} 个溢出警告")
            else:
                print(f"✅ 无溢出警告")
            
            # Check signal ranges
            valid_trend = trend_score[~np.isnan(trend_score)]
            valid_emotion = emotion_index[~np.isnan(emotion_index)]
            
            print(f"趋势得分: 范围 {np.min(valid_trend):.3f} ~ {np.max(valid_trend):.3f}")
            print(f"情绪指数: 范围 {np.min(valid_emotion):.3f} ~ {np.max(valid_emotion):.3f}")
            
            # Check for reasonable signal distribution
            strong_bullish = np.sum(valid_trend > 0.5)
            strong_bearish = np.sum(valid_trend < -0.5)
            
            print(f"强多头信号: {strong_bullish} ({strong_bullish/len(valid_trend)*100:.1f}%)")
            print(f"强空头信号: {strong_bearish} ({strong_bearish/len(valid_trend)*100:.1f}%)")
            
    except Exception as e:
        print(f"❌ 真实数据测试错误: {e}")

def main():
    print("🔧 数值稳定性测试")
    print("=" * 50)
    
    test_extreme_values()
    test_nan_handling()
    test_zero_variance()
    test_realistic_crypto_data()
    
    print("\n" + "=" * 50)
    print("✅ 所有测试完成")

if __name__ == "__main__":
    main()