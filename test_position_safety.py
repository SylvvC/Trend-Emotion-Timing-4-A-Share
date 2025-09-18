#!/usr/bin/env python3
"""
持仓管理安全性测试脚本
测试Redis存取的数据类型安全性和异常处理
"""

import sys
import os
import asyncio
import json
import math
from datetime import datetime

# 添加src路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from futures_trader import FuturesTrader

async def test_position_data_safety():
    """测试持仓数据的安全性"""
    print("🧪 开始持仓数据安全性测试...")

    # 创建测试用的futures_trader实例（不需要真实API）
    trader = FuturesTrader()

    # 测试_safe_float方法
    print("\n📊 测试 _safe_float 方法:")
    test_cases_float = [
        (None, 0.0, "None值"),
        ("123.45", 123.45, "正常字符串数字"),
        (123.45, 123.45, "正常浮点数"),
        ("invalid", 0.0, "无效字符串"),
        (float('nan'), 0.0, "NaN值"),
        (float('inf'), 0.0, "正无穷"),
        (float('-inf'), 0.0, "负无穷"),
        (1e15, 0.0, "极大数值"),
        (-1e15, 0.0, "极小数值"),
        ("", 0.0, "空字符串"),
        ([], 0.0, "列表类型"),
        ({}, 0.0, "字典类型")
    ]

    for value, expected, description in test_cases_float:
        result = trader._safe_float(value)
        status = "✅" if result == expected else "❌"
        print(f"  {status} {description}: {value} -> {result} (期望: {expected})")

    # 测试_safe_int方法
    print("\n🔢 测试 _safe_int 方法:")
    test_cases_int = [
        (None, 1, "None值"),
        ("20", 20, "正常字符串数字"),
        (20, 20, "正常整数"),
        ("invalid", 1, "无效字符串"),
        (0, 1, "零值（不合理）"),
        (-5, 1, "负数（不合理）"),
        (1001, 1, "过大值（不合理）"),
        ("20.5", 20, "浮点字符串"),
        ([], 1, "列表类型")
    ]

    for value, expected, description in test_cases_int:
        result = trader._safe_int(value)
        status = "✅" if result == expected else "❌"
        print(f"  {status} {description}: {value} -> {result} (期望: {expected})")

    # 测试持仓数据结构
    print("\n💼 测试持仓数据结构:")

    # 模拟危险的持仓数据
    dangerous_positions = {
        "BTC/USDT": {
            "symbol": "BTC/USDT",
            "side": "long",
            "size": float('nan'),  # NaN值
            "entry_price": 50000.0,
            "leverage": 20,
            "open_time": datetime.now().isoformat(),
            "signal_info": {},
            "order_id": "12345",
            "stop_loss_price": 48500.0,
            "take_profit_price": 52000.0
        },
        "ETH/USDT": {
            "symbol": "ETH/USDT",
            "side": "long",
            "size": 0.1,
            "entry_price": float('inf'),  # 无穷大值
            "leverage": 20,
            "open_time": datetime.now().isoformat(),
            "signal_info": {},
            "order_id": "12346",
            "stop_loss_price": 2900.0,
            "take_profit_price": 3200.0
        },
        "INVALID/PAIR": {
            "symbol": "INVALID/PAIR",
            "side": "long",
            "size": "not_a_number",  # 字符串
            "entry_price": -100,  # 负价格
            "leverage": "twenty",  # 字符串杠杆
            "open_time": datetime.now().isoformat(),
            "signal_info": "not_a_dict",  # 不是字典
            "order_id": None,  # None值
            "stop_loss_price": 0,  # 零值
            "take_profit_price": []  # 列表类型
        }
    }

    # 设置危险数据到trader
    trader.active_positions = dangerous_positions

    # 尝试保存到Redis (模拟，实际不连接)
    print("\n💾 模拟Redis保存过程:")

    # 验证和清理持仓数据（复制save_positions的逻辑）
    sanitized_positions = {}
    for symbol, position in trader.active_positions.items():
        try:
            # 验证必要字段存在且为有效数值
            sanitized_position = {
                'symbol': str(symbol),
                'side': str(position.get('side', 'long')),
                'size': trader._safe_float(position.get('size', 0)),
                'entry_price': trader._safe_float(position.get('entry_price', 0)),
                'leverage': trader._safe_int(position.get('leverage', trader.leverage)),
                'open_time': str(position.get('open_time', datetime.now().isoformat())),
                'signal_info': position.get('signal_info', {}) if isinstance(position.get('signal_info'), dict) else {},
                'order_id': str(position.get('order_id', '')),
                'stop_loss_price': trader._safe_float(position.get('stop_loss_price', 0)),
                'take_profit_price': trader._safe_float(position.get('take_profit_price', 0))
            }

            # 验证关键数值的合理性
            if (sanitized_position['size'] > 0 and
                sanitized_position['entry_price'] > 0 and
                sanitized_position['stop_loss_price'] > 0 and
                sanitized_position['take_profit_price'] > 0):
                sanitized_positions[symbol] = sanitized_position
                print(f"  ✅ {symbol}: 数据验证通过")
            else:
                print(f"  ❌ {symbol}: 数据验证失败 - 包含无效数值")
                print(f"      size: {sanitized_position['size']}")
                print(f"      entry_price: {sanitized_position['entry_price']}")
                print(f"      stop_loss_price: {sanitized_position['stop_loss_price']}")
                print(f"      take_profit_price: {sanitized_position['take_profit_price']}")

        except Exception as pos_error:
            print(f"  ❌ {symbol}: 处理失败 - {pos_error}")
            continue

    print(f"\n📊 测试结果:")
    print(f"  原始持仓数量: {len(dangerous_positions)}")
    print(f"  通过验证的持仓数量: {len(sanitized_positions)}")
    print(f"  数据清理效果: {len(dangerous_positions) - len(sanitized_positions)} 个危险持仓被过滤")

    # 测试JSON序列化安全性
    print(f"\n🔄 测试JSON序列化:")
    try:
        positions_data = {
            'positions': sanitized_positions,
            'saved_at': datetime.now().isoformat(),
            'version': '1.0'
        }

        json_str = json.dumps(positions_data, ensure_ascii=False, indent=2)
        print(f"  ✅ JSON序列化成功，长度: {len(json_str)} 字符")

        # 测试反序列化
        parsed_data = json.loads(json_str)
        print(f"  ✅ JSON反序列化成功")

        # 验证数据完整性
        if parsed_data.get('version') == '1.0' and 'positions' in parsed_data:
            print(f"  ✅ 数据格式验证通过")
        else:
            print(f"  ❌ 数据格式验证失败")

    except Exception as json_error:
        print(f"  ❌ JSON处理失败: {json_error}")

    print(f"\n🎉 持仓数据安全性测试完成！")

if __name__ == "__main__":
    asyncio.run(test_position_data_safety())