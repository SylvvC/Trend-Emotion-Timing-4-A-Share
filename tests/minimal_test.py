import sys
import os
import numpy as np

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

print("Testing enhanced indicators...")

try:
    from core.technical_indicators import TechnicalIndicators
    print("✓ TechnicalIndicators imported")

    # Test with enhanced indicators enabled
    ti = TechnicalIndicators(enable_enhanced_indicators=True)
    print("✓ Enhanced indicators enabled")

    # Generate test data
    np.random.seed(42)
    prices = np.random.uniform(50000, 55000, 168)  # 7 days of hourly data
    oi_data = np.random.uniform(1e9, 5e9, 168)
    long_liq = np.random.uniform(10000, 100000, 168)
    short_liq = np.random.uniform(5000, 80000, 168)
    buy_vol = np.random.uniform(100, 1000, 168)
    sell_vol = np.random.uniform(100, 1000, 168)

    print("✓ Test data generated")

    # Test OI indicators
    try:
        oi_divergence = ti.calculate_oi_price_divergence_signal(prices, oi_data, 24)
        print(f"✓ OI divergence: latest={oi_divergence[-1]:.3f}, signals={np.count_nonzero(oi_divergence)}")

        oi_momentum = ti.calculate_oi_momentum_signal(oi_data, 24)
        print(f"✓ OI momentum: latest={oi_momentum[-1]:.3f}, signals={np.count_nonzero(oi_momentum)}")
    except Exception as e:
        print(f"✗ OI indicators failed: {e}")

    # Test liquidation indicators
    try:
        liq_pressure = ti.calculate_liquidation_pressure_signal(long_liq, short_liq, 15)
        print(f"✓ Liquidation pressure: latest={liq_pressure[-1]:.3f}, signals={np.count_nonzero(liq_pressure)}")
    except Exception as e:
        print(f"✗ Liquidation indicators failed: {e}")

    # Test orderbook indicators
    try:
        flow_imbalance = ti.calculate_order_flow_imbalance_signal(buy_vol, sell_vol, 10)
        print(f"✓ Order flow imbalance: latest={flow_imbalance[-1]:.3f}, signals={np.count_nonzero(flow_imbalance)}")

        pressure = ti.calculate_bid_ask_pressure_signal(buy_vol, sell_vol, 5)
        print(f"✓ Bid-ask pressure: latest={pressure[-1]:.3f}, signals={np.count_nonzero(pressure)}")
    except Exception as e:
        print(f"✗ Orderbook indicators failed: {e}")

    # Test overall enhanced indicators
    try:
        high = prices * 1.01
        low = prices * 0.99

        enhanced_trend = ti.calculate_enhanced_trend_score(prices, oi_data=oi_data)

        # Format data for emotion calculation
        order_flow_data = {
            'buy_volume': buy_vol,
            'sell_volume': sell_vol,
            'bid_depth': buy_vol,
            'ask_depth': sell_vol
        }

        liquidation_data = {
            'long_liquidations': long_liq,
            'short_liquidations': short_liq
        }

        enhanced_emotion = ti.calculate_enhanced_emotion_index(
            high, low, prices,
            order_flow_data=order_flow_data,
            liquidation_data=liquidation_data
        )

        print(f"✓ Enhanced trend score: {enhanced_trend[-1]:.3f}")
        print(f"✓ Enhanced emotion index: {enhanced_emotion[-1]:.3f}")
        print(f"✓ Timing indicator: {enhanced_trend[-1] - enhanced_emotion[-1]:.3f}")

    except Exception as e:
        print(f"✗ Overall indicators failed: {e}")

    print("\n✅ All enhanced indicators tests completed!")

except ImportError as e:
    print(f"✗ Import failed: {e}")
except Exception as e:
    print(f"✗ Test failed: {e}")
    import traceback
    traceback.print_exc()