#!/usr/bin/env python3
"""
调试信号数据脚本 - 检查Redis中存储的信号数据
"""

import redis
import json
import sys
import os
import numpy as np

# 添加项目路径
project_path = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_path)
sys.path.append(os.path.join(project_path, 'src'))

def debug_signal_data():
    try:
        from config import signal_db
        print(f"连接Redis: {signal_db}")

        # 连接Redis
        r = redis.from_url(signal_db)

        # 获取所有信号键
        timeframes = ["15m", "1h", "4h", "1d"]

        for timeframe in timeframes:
            print(f"\n=== {timeframe} 时间框架 ===")
            pattern = f"tet:signal:{timeframe}:*"
            keys = r.keys(pattern)

            if not keys:
                print(f"未找到 {timeframe} 信号数据")
                continue

            print(f"找到 {len(keys)} 个信号")

            # 检查前5个信号的详细数据
            for i, key in enumerate(keys[:5]):
                key_str = key.decode('utf-8')
                symbol = key_str.split(':')[-1].replace('_', '/')

                data = r.get(key)
                if data:
                    try:
                        signal_info = json.loads(data)

                        print(f"\n{i+1}. {symbol}:")
                        print(f"   signal_type: {signal_info.get('signal_type', 'N/A')}")
                        print(f"   anchored_trend: {signal_info.get('anchored_trend', 'N/A')}")
                        print(f"   emotion_index: {signal_info.get('emotion_index', 'N/A')}")
                        print(f"   timing_indicator: {signal_info.get('timing_indicator', 'N/A')}")
                        print(f"   price: {signal_info.get('price', 'N/A')}")
                        print(f"   calculated_at: {signal_info.get('calculated_at', 'N/A')}")

                        # 检查数据类型和有效性
                        anchored_trend = signal_info.get('anchored_trend', 0)
                        emotion_index = signal_info.get('emotion_index', 0)

                        print(f"   anchored_trend类型: {type(anchored_trend)}")
                        print(f"   emotion_index类型: {type(emotion_index)}")

                        if isinstance(anchored_trend, (int, float)):
                            is_valid_trend = anchored_trend != 0 and not np.isnan(anchored_trend)
                            print(f"   anchored_trend有效: {is_valid_trend}")

                        if isinstance(emotion_index, (int, float)):
                            is_valid_emotion = emotion_index != 0 and not np.isnan(emotion_index)
                            print(f"   emotion_index有效: {is_valid_emotion}")

                    except json.JSONDecodeError as e:
                        print(f"   JSON解析错误: {e}")
                else:
                    print(f"   {symbol}: 无数据")

            # 统计该时间框架的数据
            valid_trends = []
            valid_emotions = []

            for key in keys:
                data = r.get(key)
                if data:
                    try:
                        signal_info = json.loads(data)

                        anchored_trend = signal_info.get('anchored_trend', 0)
                        emotion_index = signal_info.get('emotion_index', 0)

                        if isinstance(anchored_trend, (int, float)) and anchored_trend != 0 and not np.isnan(anchored_trend):
                            valid_trends.append(abs(anchored_trend))

                        if isinstance(emotion_index, (int, float)) and emotion_index != 0 and not np.isnan(emotion_index):
                            valid_emotions.append(emotion_index)

                    except (json.JSONDecodeError, TypeError):
                        continue

            print(f"\n{timeframe} 统计:")
            print(f"  有效趋势强度数据: {len(valid_trends)}/{len(keys)}")
            print(f"  有效情绪指数数据: {len(valid_emotions)}/{len(keys)}")

            if valid_trends:
                avg_trend = sum(valid_trends) / len(valid_trends)
                print(f"  平均趋势强度: {avg_trend:.6f}")
                print(f"  趋势强度范围: {min(valid_trends):.6f} - {max(valid_trends):.6f}")

            if valid_emotions:
                avg_emotion = sum(valid_emotions) / len(valid_emotions)
                print(f"  平均情绪指数: {avg_emotion:.6f}")
                print(f"  情绪指数范围: {min(valid_emotions):.6f} - {max(valid_emotions):.6f}")

    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_signal_data()