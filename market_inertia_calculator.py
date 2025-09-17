"""
Market Inertia Calculator for Cryptocurrency Trading
基于OI、volume、liquidation、ask/bid数据设计的惯性函数

This module implements the inertia function discussed, combining:
- Order Flow Imbalance (OFI) from bid/ask pressure
- Open Interest changes (dOI)
- Liquidation pressure
- Bid-Ask spread and imbalance
- Volume momentum

The inertia value is mapped to [-0.5, 0.5] range representing price movement momentum and resistance.
"""

import asyncio
import json
import logging
import numpy as np
import pandas as pd
import redis.asyncio as redis
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import warnings
from dataclasses import dataclass
import sys
import os

# Add src path for existing modules
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from data_processor import CryptoDataProcessor
from config import *

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class InertiaComponents:
    """惯性函数组件数据结构"""
    ofi: float  # Order Flow Imbalance [-1, 1]
    d_oi: float  # Open Interest change [-1, 1]
    liquidation: float  # Liquidation pressure [-1, 1]
    bid_ask_pressure: float  # Bid-Ask pressure [-1, 1]
    volume_momentum: float  # Volume momentum [-1, 1]
    timestamp: datetime

@dataclass
class InertiaWeights:
    """惯性函数权重配置"""
    ofi: float = 0.35
    d_oi: float = 0.20
    liquidation: float = 0.25
    bid_ask_pressure: float = 0.10
    volume_momentum: float = 0.10

class MarketInertiaCalculator:
    """
    市场惯性计算器

    根据讨论的设计思路实现惯性函数:
    1. 挂单压力 (Order Flow Imbalance)
    2. 持仓变化 (Open Interest Delta)
    3. 爆仓压力 (Liquidation Pressure)
    4. 买卖盘压差 (Bid-Ask Pressure)
    5. 成交量动量 (Volume Momentum)

    最终惯性值映射到 [-0.5, 0.5] 区间
    """

    def __init__(self, weights: Optional[InertiaWeights] = None):
        self.weights = weights or InertiaWeights()
        self.normalize_weights()

        # Redis connections for different data sources
        self.redis_clients = {}

        # Parameters for calculations
        self.window_size = 10  # 计算窗口大小
        self.eps = 1e-10  # 数值稳定性常数
        self.tanh_k = 1.5  # tanh映射参数

        # Caching for rolling calculations
        self.rolling_cache = {}

        logger.info(f"MarketInertiaCalculator initialized with weights: {self.weights}")

    def normalize_weights(self):
        """确保权重和为1"""
        total = self.weights.ofi + self.weights.d_oi + self.weights.liquidation + \
                self.weights.bid_ask_pressure + self.weights.volume_momentum

        if total <= 0:
            raise ValueError("Total weights must be positive")

        self.weights.ofi /= total
        self.weights.d_oi /= total
        self.weights.liquidation /= total
        self.weights.bid_ask_pressure /= total
        self.weights.volume_momentum /= total

    async def initialize_redis_connections(self):
        """初始化Redis连接"""
        try:
            self.redis_clients = {
                'oi': await redis.from_url(oi_db),      # DB 0: Open Interest
                'liq': await redis.from_url(liq_db),    # DB 1: Liquidation
                'signal': await redis.from_url(signal_db),  # DB 2: Signals
                'ob': await redis.from_url(ob_db),      # DB 3: Order Book
                'ticker': await redis.from_url(ticker_db)   # DB 4: Ticker
            }
            logger.info("Redis connections initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Redis connections: {e}")
            raise

    async def cleanup_redis_connections(self):
        """清理Redis连接"""
        for name, client in self.redis_clients.items():
            try:
                await client.close()
            except Exception as e:
                logger.warning(f"Error closing Redis connection {name}: {e}")
        self.redis_clients = {}

    def safe_divide(self, numerator: float, denominator: float, default: float = 0.0) -> float:
        """安全除法，避免除零错误"""
        if abs(denominator) < self.eps:
            return default
        return np.clip(numerator / denominator, -1e6, 1e6)

    def clip_and_normalize(self, value: float, clip_range: float = 5.0) -> float:
        """裁剪并归一化到[-1, 1]范围"""
        clipped = np.clip(value, -clip_range, clip_range)
        return clipped / clip_range

    def calculate_order_flow_imbalance(self, bid_size: float, ask_size: float,
                                     prev_bid_size: float, prev_ask_size: float) -> float:
        """
        计算订单流失衡 (Order Flow Imbalance)

        Args:
            bid_size: 当前买单量
            ask_size: 当前卖单量
            prev_bid_size: 上一期买单量
            prev_ask_size: 上一期卖单量

        Returns:
            归一化的OFI值 [-1, 1]
        """
        # 计算买单和卖单变化
        delta_bid = bid_size - prev_bid_size
        delta_ask = ask_size - prev_ask_size

        # OFI = 买单净增加 - 卖单净增加
        ofi_raw = delta_bid - delta_ask

        # 基于中位数绝对偏差进行归一化
        # 这里简化为固定标准化，实际应用中应使用滚动统计
        median_abs_ofi = abs(ofi_raw) + self.eps
        ofi_normalized = self.safe_divide(ofi_raw, median_abs_ofi * 5)

        return self.clip_and_normalize(ofi_normalized)

    def calculate_oi_change(self, current_oi: float, previous_oi: float,
                           baseline_oi: float) -> float:
        """
        计算持仓变化 (Open Interest Delta)

        Args:
            current_oi: 当前持仓量
            previous_oi: 上一期持仓量
            baseline_oi: 基准持仓量（通常是滚动均值）

        Returns:
            归一化的dOI值 [-1, 1]
        """
        # 计算相对变化
        oi_change = current_oi - previous_oi
        oi_change_rate = self.safe_divide(oi_change, max(baseline_oi, self.eps))

        # 使用tanh进行软归一化
        return np.tanh(oi_change_rate * 2)  # 放大系数调整敏感度

    def calculate_liquidation_pressure(self, long_liq: float, short_liq: float,
                                     avg_volume: float) -> float:
        """
        计算爆仓压力 (Liquidation Pressure)

        Args:
            long_liq: 多单爆仓量
            short_liq: 空单爆仓量
            avg_volume: 平均成交量（用于归一化）

        Returns:
            归一化的爆仓压力值 [-1, 1]
        """
        # 净爆仓量：正值表示多单爆仓多，负值表示空单爆仓多
        net_liquidation = long_liq - short_liq

        # 相对于平均成交量的归一化
        if avg_volume > self.eps:
            liq_ratio = net_liquidation / avg_volume
        else:
            liq_ratio = 0

        # 使用tanh映射到[-1, 1]
        return np.tanh(liq_ratio)

    def calculate_bid_ask_pressure(self, bid_size: float, ask_size: float,
                                 bid_price: float, ask_price: float) -> float:
        """
        计算买卖盘压力 (Bid-Ask Pressure)

        结合买卖盘数量差和价差影响

        Args:
            bid_size: 买单量
            ask_size: 卖单量
            bid_price: 买单价格
            ask_price: 卖单价格

        Returns:
            归一化的买卖盘压力值 [-1, 1]
        """
        # 买卖盘数量失衡
        total_size = bid_size + ask_size + self.eps
        size_imbalance = (bid_size - ask_size) / total_size

        # 价差影响（价差越大，阻力越大）
        mid_price = (bid_price + ask_price) / 2
        spread_ratio = self.safe_divide(ask_price - bid_price, mid_price)

        # 综合买卖盘压力：数量失衡受价差影响调整
        # 价差大时，买卖盘失衡的影响降低
        spread_factor = 1 / (1 + spread_ratio * 100)  # 价差越大，因子越小

        return size_imbalance * spread_factor

    def calculate_volume_momentum(self, current_volume: float, prev_volumes: List[float],
                                current_price: float, prev_prices: List[float]) -> float:
        """
        计算成交量动量 (Volume Momentum)

        Args:
            current_volume: 当前成交量
            prev_volumes: 历史成交量序列
            current_price: 当前价格
            prev_prices: 历史价格序列

        Returns:
            归一化的成交量动量值 [-1, 1]
        """
        if len(prev_volumes) == 0 or len(prev_prices) == 0:
            return 0.0

        # 计算价格变化方向
        price_change = current_price - prev_prices[-1]
        price_direction = np.sign(price_change)

        # 计算成交量相对变化
        avg_volume = np.mean(prev_volumes)
        volume_change = self.safe_divide(
            current_volume - avg_volume,
            avg_volume + self.eps
        )

        # 带符号的成交量动量：方向 * 成交量变化
        signed_volume_momentum = price_direction * volume_change

        # 使用tanh归一化
        return np.tanh(signed_volume_momentum)

    def calculate_inertia_score(self, components: InertiaComponents) -> float:
        """
        计算最终惯性分数

        Args:
            components: 惯性组件数据

        Returns:
            惯性分数 [-0.5, 0.5]
        """
        # 线性加权组合
        score_raw = (
            self.weights.ofi * components.ofi +
            self.weights.d_oi * components.d_oi +
            self.weights.liquidation * components.liquidation +
            self.weights.bid_ask_pressure * components.bid_ask_pressure +
            self.weights.volume_momentum * components.volume_momentum
        )

        # 使用tanh映射到[-1, 1]，再缩放到[-0.5, 0.5]
        return 0.5 * np.tanh(self.tanh_k * score_raw)

    async def fetch_market_data(self, symbol: str) -> Dict[str, Any]:
        """
        获取计算惯性所需的市场数据

        Args:
            symbol: 交易对符号

        Returns:
            包含各类市场数据的字典
        """
        data = {}

        try:
            # 获取订单簿数据
            if 'ob' in self.redis_clients:
                ob_key = f"orderbook:{symbol.replace('/', '')}"
                ob_data = await self.redis_clients['ob'].get(ob_key)
                if ob_data:
                    data['orderbook'] = json.loads(ob_data)

            # 获取持仓量数据
            if 'oi' in self.redis_clients:
                oi_key = f"oi:{symbol.replace('/', '')}"
                oi_data = await self.redis_clients['oi'].get(oi_key)
                if oi_data:
                    data['open_interest'] = json.loads(oi_data)

            # 获取爆仓数据
            if 'liq' in self.redis_clients:
                liq_key = f"liquidation:{symbol.replace('/', '')}"
                liq_data = await self.redis_clients['liq'].get(liq_key)
                if liq_data:
                    data['liquidation'] = json.loads(liq_data)

            # 获取ticker数据
            if 'ticker' in self.redis_clients:
                ticker_key = f"ticker:{symbol.replace('/', '')}"
                ticker_data = await self.redis_clients['ticker'].get(ticker_key)
                if ticker_data:
                    data['ticker'] = json.loads(ticker_data)

        except Exception as e:
            logger.error(f"Error fetching market data for {symbol}: {e}")

        return data

    async def calculate_symbol_inertia(self, symbol: str) -> Optional[Tuple[float, InertiaComponents]]:
        """
        计算单个交易对的惯性值

        Args:
            symbol: 交易对符号

        Returns:
            (惯性值, 组件详情) 或 None
        """
        try:
            # 获取市场数据
            market_data = await self.fetch_market_data(symbol)

            if not market_data:
                logger.warning(f"No market data available for {symbol}")
                return None

            # 解析订单簿数据
            orderbook = market_data.get('orderbook', {})
            bid_price = orderbook.get('bid', 0)
            ask_price = orderbook.get('ask', 0)
            bid_size = orderbook.get('bid_size', 0)
            ask_size = orderbook.get('ask_size', 0)

            # 解析持仓量数据
            oi_data = market_data.get('open_interest', {})
            current_oi = oi_data.get('current', 0)

            # 解析爆仓数据
            liq_data = market_data.get('liquidation', {})
            long_liq = liq_data.get('long_liquidation', 0)
            short_liq = liq_data.get('short_liquidation', 0)

            # 解析ticker数据
            ticker_data = market_data.get('ticker', {})
            current_volume = ticker_data.get('volume', 0)
            current_price = ticker_data.get('price', (bid_price + ask_price) / 2)

            # 获取历史数据（从缓存或重新计算）
            prev_data = await self.get_previous_data(symbol)

            # 计算各个组件
            ofi = self.calculate_order_flow_imbalance(
                bid_size, ask_size,
                prev_data.get('bid_size', bid_size),
                prev_data.get('ask_size', ask_size)
            )

            d_oi = self.calculate_oi_change(
                current_oi,
                prev_data.get('oi', current_oi),
                prev_data.get('oi_baseline', current_oi)
            )

            liquidation = self.calculate_liquidation_pressure(
                long_liq, short_liq,
                prev_data.get('avg_volume', current_volume)
            )

            bid_ask_pressure = self.calculate_bid_ask_pressure(
                bid_size, ask_size, bid_price, ask_price
            )

            volume_momentum = self.calculate_volume_momentum(
                current_volume,
                prev_data.get('volumes', [current_volume]),
                current_price,
                prev_data.get('prices', [current_price])
            )

            # 创建组件对象
            components = InertiaComponents(
                ofi=ofi,
                d_oi=d_oi,
                liquidation=liquidation,
                bid_ask_pressure=bid_ask_pressure,
                volume_momentum=volume_momentum,
                timestamp=datetime.now()
            )

            # 计算最终惯性分数
            inertia_score = self.calculate_inertia_score(components)

            # 更新历史数据缓存
            await self.update_previous_data(symbol, {
                'bid_size': bid_size,
                'ask_size': ask_size,
                'oi': current_oi,
                'volume': current_volume,
                'price': current_price
            })

            logger.debug(f"{symbol} inertia: {inertia_score:.4f}, components: "
                        f"OFI={ofi:.3f}, dOI={d_oi:.3f}, LIQ={liquidation:.3f}, "
                        f"BAP={bid_ask_pressure:.3f}, VOL={volume_momentum:.3f}")

            return inertia_score, components

        except Exception as e:
            logger.error(f"Error calculating inertia for {symbol}: {e}")
            return None

    async def get_previous_data(self, symbol: str) -> Dict:
        """获取历史数据用于计算变化"""
        cache_key = f"inertia_cache:{symbol}"

        if 'signal' in self.redis_clients:
            try:
                cached_data = await self.redis_clients['signal'].get(cache_key)
                if cached_data:
                    return json.loads(cached_data)
            except Exception as e:
                logger.debug(f"Error loading cache for {symbol}: {e}")

        return {}

    async def update_previous_data(self, symbol: str, current_data: Dict):
        """更新历史数据缓存"""
        cache_key = f"inertia_cache:{symbol}"

        # 获取现有缓存
        prev_data = await self.get_previous_data(symbol)

        # 更新滚动数据
        volumes = prev_data.get('volumes', [])
        volumes.append(current_data['volume'])
        if len(volumes) > self.window_size:
            volumes = volumes[-self.window_size:]

        prices = prev_data.get('prices', [])
        prices.append(current_data['price'])
        if len(prices) > self.window_size:
            prices = prices[-self.window_size:]

        # 计算基准值
        oi_baseline = np.mean([current_data['oi']] + prev_data.get('oi_history', []))
        avg_volume = np.mean(volumes)

        # 准备新的缓存数据
        new_cache = {
            'bid_size': current_data.get('bid_size', 0),
            'ask_size': current_data.get('ask_size', 0),
            'oi': current_data.get('oi', 0),
            'oi_baseline': oi_baseline,
            'volumes': volumes,
            'prices': prices,
            'avg_volume': avg_volume,
            'timestamp': datetime.now().isoformat()
        }

        # 存储到Redis
        if 'signal' in self.redis_clients:
            try:
                await self.redis_clients['signal'].setex(
                    cache_key, 3600,  # 1小时过期
                    json.dumps(new_cache)
                )
            except Exception as e:
                logger.debug(f"Error updating cache for {symbol}: {e}")

    async def calculate_multiple_symbols_inertia(self, symbols: List[str]) -> Dict[str, Dict]:
        """
        并发计算多个交易对的惯性值

        Args:
            symbols: 交易对列表

        Returns:
            {symbol: {inertia: float, components: InertiaComponents, timestamp: str}}
        """
        async def calculate_single(symbol: str):
            result = await self.calculate_symbol_inertia(symbol)
            if result:
                inertia_score, components = result
                return symbol, {
                    'inertia': inertia_score,
                    'components': {
                        'ofi': components.ofi,
                        'd_oi': components.d_oi,
                        'liquidation': components.liquidation,
                        'bid_ask_pressure': components.bid_ask_pressure,
                        'volume_momentum': components.volume_momentum
                    },
                    'timestamp': components.timestamp.isoformat()
                }
            return symbol, None

        # 并发处理
        tasks = [calculate_single(symbol) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 整理结果
        inertia_results = {}
        for result in results:
            if isinstance(result, tuple) and result[1] is not None:
                symbol, data = result
                inertia_results[symbol] = data
            elif isinstance(result, Exception):
                logger.error(f"Error in batch calculation: {result}")

        return inertia_results

    def interpret_inertia_signal(self, inertia_value: float) -> Dict[str, Any]:
        """
        解释惯性值的交易含义

        Args:
            inertia_value: 惯性值 [-0.5, 0.5]

        Returns:
            包含信号解释的字典
        """
        abs_value = abs(inertia_value)

        if inertia_value > 0.3:
            signal = "STRONG_MOMENTUM_UP"
            description = "强烈上涨动量，价格惯性向上"
        elif inertia_value > 0.1:
            signal = "MOMENTUM_UP"
            description = "上涨动量，价格倾向继续上涨"
        elif inertia_value < -0.3:
            signal = "STRONG_MOMENTUM_DOWN"
            description = "强烈下跌动量，价格惯性向下"
        elif inertia_value < -0.1:
            signal = "MOMENTUM_DOWN"
            description = "下跌动量，价格倾向继续下跌"
        else:
            signal = "NEUTRAL"
            description = "动量中性，价格方向不明确"

        # 强度评级
        strength = min(abs_value * 2, 1.0)  # 映射到[0, 1]

        return {
            'signal': signal,
            'description': description,
            'strength': strength,
            'direction': 'up' if inertia_value > 0 else 'down' if inertia_value < 0 else 'neutral'
        }

# 示例使用和测试函数
async def test_inertia_calculator():
    """测试惯性计算器功能"""
    logger.info("Testing Market Inertia Calculator...")

    # 创建计算器实例
    calculator = MarketInertiaCalculator()

    try:
        # 初始化Redis连接
        await calculator.initialize_redis_connections()

        # 测试单个交易对
        test_symbol = "BTC/USDT"
        result = await calculator.calculate_symbol_inertia(test_symbol)

        if result:
            inertia_score, components = result
            interpretation = calculator.interpret_inertia_signal(inertia_score)

            logger.info(f"\n{test_symbol} 惯性分析结果:")
            logger.info(f"惯性值: {inertia_score:.4f}")
            logger.info(f"信号: {interpretation['signal']}")
            logger.info(f"描述: {interpretation['description']}")
            logger.info(f"强度: {interpretation['strength']:.2f}")

            logger.info(f"\n组件详情:")
            logger.info(f"订单流失衡 (OFI): {components.ofi:.4f}")
            logger.info(f"持仓变化 (dOI): {components.d_oi:.4f}")
            logger.info(f"爆仓压力: {components.liquidation:.4f}")
            logger.info(f"买卖盘压力: {components.bid_ask_pressure:.4f}")
            logger.info(f"成交量动量: {components.volume_momentum:.4f}")
        else:
            logger.warning(f"无法计算 {test_symbol} 的惯性值")

        # 测试多个交易对
        test_symbols = ["BTC/USDT", "ETH/USDT", "BNB/USDT"]
        multi_results = await calculator.calculate_multiple_symbols_inertia(test_symbols)

        logger.info(f"\n多交易对惯性分析:")
        for symbol, data in multi_results.items():
            if data:
                logger.info(f"{symbol}: 惯性={data['inertia']:.4f}")

    except Exception as e:
        logger.error(f"Test failed: {e}")
    finally:
        # 清理连接
        await calculator.cleanup_redis_connections()

def demonstrate_inertia_calculation():
    """演示惯性计算的数值示例"""
    logger.info("\n=== 惯性计算数值示例 ===")

    calculator = MarketInertiaCalculator()

    # 示例数据
    examples = [
        {
            "name": "强势上涨场景",
            "ofi": 0.8,      # 买单大幅增加
            "d_oi": 0.2,     # 持仓小幅增加
            "liquidation": -0.5,  # 空单爆仓
            "bid_ask": 0.3,  # 买盘压力
            "volume": 0.6    # 成交量增加
        },
        {
            "name": "盘整震荡场景",
            "ofi": 0.1,
            "d_oi": -0.1,
            "liquidation": 0.0,
            "bid_ask": 0.0,
            "volume": 0.0
        },
        {
            "name": "下跌趋势场景",
            "ofi": -0.6,
            "d_oi": -0.3,
            "liquidation": 0.4,  # 多单爆仓
            "bid_ask": -0.4,
            "volume": -0.2
        }
    ]

    for example in examples:
        components = InertiaComponents(
            ofi=example["ofi"],
            d_oi=example["d_oi"],
            liquidation=example["liquidation"],
            bid_ask_pressure=example["bid_ask"],
            volume_momentum=example["volume"],
            timestamp=datetime.now()
        )

        inertia_score = calculator.calculate_inertia_score(components)
        interpretation = calculator.interpret_inertia_signal(inertia_score)

        logger.info(f"\n{example['name']}:")
        logger.info(f"  组件值: OFI={example['ofi']:.1f}, dOI={example['d_oi']:.1f}, "
                   f"LIQ={example['liquidation']:.1f}, BAP={example['bid_ask']:.1f}, "
                   f"VOL={example['volume']:.1f}")
        logger.info(f"  惯性值: {inertia_score:.4f}")
        logger.info(f"  信号: {interpretation['signal']}")
        logger.info(f"  方向: {interpretation['direction']}, 强度: {interpretation['strength']:.2f}")

if __name__ == "__main__":
    # 运行数值演示
    demonstrate_inertia_calculation()

    # 运行实际测试
    print("\n" + "="*50)
    asyncio.run(test_inertia_calculator())