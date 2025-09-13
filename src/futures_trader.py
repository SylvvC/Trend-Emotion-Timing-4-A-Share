#!/usr/bin/env python3
"""
合约交易模块 - 自动执行买卖信号的合约交易
"""

import ccxt
import asyncio
import logging
import time
from typing import Dict, Optional, List
from decimal import Decimal, ROUND_DOWN
import json
from datetime import datetime

logger = logging.getLogger(__name__)

class FuturesTrader:
    """合约交易类 - 负责执行自动化合约交易"""
    
    def __init__(self, api_key: str = None, api_secret: str = None, 
                 leverage: int = 20, position_size_usdt: float = 200.0,
                 testnet: bool = True):
        """
        初始化合约交易器
        
        Args:
            api_key: 交易所API密钥
            api_secret: 交易所API密文
            leverage: 杠杆倍数，默认20倍
            position_size_usdt: 仓位大小(USDT)，默认200U
            testnet: 是否使用测试网，默认True
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.leverage = leverage
        self.position_size_usdt = position_size_usdt
        self.testnet = testnet
        
        # 交易状态跟踪
        self.active_positions = {}  # symbol -> position_info
        self.trading_enabled = False
        self.exchange = None
        
        # 风控参数
        self.max_positions = 5  # 最大同时持仓数量
        self.stop_loss_pct = 0.05  # 止损百分比 5%
        self.take_profit_pct = 0.15  # 止盈百分比 15%
        
        logger.info(f"合约交易器初始化: 杠杆{leverage}x, 仓位{position_size_usdt}USDT, 测试网: {testnet}")
    
    async def test_network_connectivity(self):
        """测试网络连接"""
        import aiohttp
        import asyncio
        
        logger.info("🔍 开始网络连接诊断...")
        
        # 测试URL列表
        test_urls = [
            "https://api.binance.com/api/v3/ping",
            "https://fapi.binance.com/fapi/v1/ping", 
            "https://testnet.binancefuture.com/fapi/v1/ping"
        ]
        
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            for url in test_urls:
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            logger.info(f"✅ {url} - 连接正常")
                        else:
                            logger.warning(f"⚠️  {url} - HTTP {response.status}")
                except asyncio.TimeoutError:
                    logger.error(f"❌ {url} - 连接超时")
                except Exception as e:
                    logger.error(f"❌ {url} - 连接失败: {e}")
    
    async def initialize_exchange(self):
        """初始化交易所连接"""
        if not self.api_key or not self.api_secret:
            logger.warning("未提供API密钥，合约交易功能将被禁用")
            return False
        
        # 先进行网络诊断
        await self.test_network_connectivity()
        
        try:
            logger.info("正在初始化Binance合约交易连接...")
            
            # 配置选项
            exchange_config = {
                'apiKey': self.api_key,
                'secret': self.api_secret,
                'sandbox': self.testnet,
                'enableRateLimit': True,
                'timeout': 15000,  # 减少超时时间
                'options': {
                    'defaultType': 'future',
                },
            }
            
            # 如果是测试网，使用不同的URL
            if self.testnet:
                exchange_config['urls'] = {
                    'api': {
                        'public': 'https://testnet.binancefuture.com/fapi/v1',
                        'private': 'https://testnet.binancefuture.com/fapi/v1',
                    }
                }
                logger.info("🧪 使用币安测试网")
            else:
                logger.info("🌐 使用币安生产环境")
            
            # 创建交易所实例
            self.exchange = ccxt.binance(exchange_config)
            
            logger.info("正在验证API连接...")
            
            # 尝试多种连接方式
            connection_methods = [
                ("服务器时间", self.exchange.fetch_time),
                ("账户余额", self.exchange.fetch_balance),
            ]
            
            success_count = 0
            for method_name, method in connection_methods:
                try:
                    logger.info(f"测试 {method_name}...")
                    result = await method()
                    logger.info(f"✅ {method_name} - 成功")
                    success_count += 1
                    
                    # 如果是余额信息，显示详情
                    if method_name == "账户余额" and isinstance(result, dict):
                        usdt_balance = result.get('USDT', {}).get('free', 0)
                        logger.info(f"   USDT余额: {usdt_balance:.2f}")
                        
                        required_margin = self.position_size_usdt / self.leverage
                        if usdt_balance < required_margin:
                            logger.warning(f"⚠️  余额不足，建议至少: {required_margin:.2f} USDT")
                    
                except Exception as method_error:
                    logger.warning(f"⚠️  {method_name} 失败: {method_error}")
            
            # 如果至少有一个方法成功，认为连接正常
            if success_count > 0:
                # 加载市场数据
                try:
                    logger.info("正在加载交易对信息...")
                    self.exchange.load_markets()
                    logger.info("✅ 交易对信息加载完成")
                except Exception as market_error:
                    logger.warning(f"⚠️  市场数据加载失败: {market_error}")
                
                logger.info("🎉 合约交易器初始化成功")
                self.trading_enabled = True
                return True
            else:
                logger.error("❌ 所有连接方法都失败")
                raise Exception("无法建立有效连接")
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ 交易所初始化失败: {error_msg}")
            
            # 详细错误诊断
            if "Invalid API-key" in error_msg:
                logger.error("🔑 API密钥无效")
                logger.info("💡 解决方案: 检查API密钥是否正确复制")
            elif "Signature for this request is not valid" in error_msg:
                logger.error("🔐 API签名验证失败")
                logger.info("💡 解决方案: 检查API密文是否正确")
            elif "IP address access denied" in error_msg:
                logger.error("🌐 IP地址被拒绝")
                logger.info("💡 解决方案: 检查API的IP白名单设置或移除IP限制")
            elif "Permission denied" in error_msg or "not authorized" in error_msg:
                logger.error("🚫 权限不足")
                logger.info("💡 解决方案: 确保API密钥已开通合约交易权限")
            elif "timeout" in error_msg.lower() or "time" in error_msg.lower():
                logger.error("⏰ 网络连接问题")
                logger.info("💡 解决方案: 检查网络连接，考虑使用VPN或代理")
            elif "ConnectTimeout" in error_msg or "ReadTimeout" in error_msg:
                logger.error("🌐 网络超时")
                logger.info("💡 解决方案: 检查防火墙设置，或更换网络环境")
            else:
                logger.error("❓ 其他错误")
                logger.info("💡 建议: 检查网络连接、防火墙设置，或联系技术支持")
                
            # 提供一些通用建议
            logger.info("\n🔧 常见解决方案:")
            logger.info("   1. 检查网络连接是否正常")
            logger.info("   2. 尝试使用VPN或代理服务器")
            logger.info("   3. 检查防火墙是否阻止了币安API")
            logger.info("   4. 确认API密钥权限和IP白名单设置")
            logger.info("   5. 暂时禁用交易功能，仅使用信号监控")
                
            self.trading_enabled = False
            return False
    
    async def set_leverage(self, symbol: str, leverage: int):
        """设置杠杆倍数"""
        try:
            if self.exchange:
                await self.exchange.set_leverage(leverage, symbol)
                logger.info(f"设置 {symbol} 杠杆为 {leverage}x")
                return True
        except Exception as e:
            logger.error(f"设置杠杆失败 {symbol}: {e}")
            return False
    
    def calculate_position_size(self, price: float) -> float:
        """计算仓位数量"""
        # 实际保证金 = 仓位价值 / 杠杆
        # 仓位价值 = position_size_usdt
        # 数量 = 仓位价值 / 价格
        quantity = self.position_size_usdt / price
        
        # 保留合理的小数位数
        if quantity >= 1:
            return round(quantity, 3)
        elif quantity >= 0.1:
            return round(quantity, 4)
        else:
            return round(quantity, 6)
    
    async def open_long_position(self, symbol: str, price: float, signal_info: Dict) -> bool:
        """开多仓"""
        if not self.trading_enabled:
            logger.warning("交易功能未启用，跳过开仓")
            return False
        
        # 检查是否已有持仓
        if symbol in self.active_positions:
            logger.info(f"已有 {symbol} 持仓，跳过开仓")
            return False
        
        # 检查最大持仓数量
        if len(self.active_positions) >= self.max_positions:
            logger.warning(f"已达到最大持仓数量 {self.max_positions}，跳过开仓")
            return False
        
        try:
            # 设置杠杆
            await self.set_leverage(symbol, self.leverage)
            
            # 计算仓位大小
            quantity = self.calculate_position_size(price)
            
            logger.info(f"准备开多仓: {symbol}, 价格: {price}, 数量: {quantity}")
            
            # 执行开仓（市价单）
            order = await self.exchange.create_market_buy_order(
                symbol=symbol,
                amount=quantity,
                params={'type': 'future'}
            )
            
            if order['status'] == 'closed':
                # 记录持仓信息
                position_info = {
                    'symbol': symbol,
                    'side': 'long',
                    'size': quantity,
                    'entry_price': order.get('average', price),
                    'leverage': self.leverage,
                    'open_time': datetime.now().isoformat(),
                    'signal_info': signal_info,
                    'order_id': order['id'],
                    'stop_loss_price': price * (1 - self.stop_loss_pct),
                    'take_profit_price': price * (1 + self.take_profit_pct)
                }
                
                self.active_positions[symbol] = position_info
                
                # 保存持仓记录
                self.save_positions()
                
                logger.info(f"开多仓成功: {symbol}, 入场价: {order.get('average', price):.4f}, "
                          f"数量: {quantity}, 订单ID: {order['id']}")
                
                return True
            else:
                logger.error(f"开仓失败: {symbol}, 订单状态: {order['status']}")
                return False
                
        except Exception as e:
            logger.error(f"开多仓异常: {symbol}, 错误: {e}")
            return False
    
    async def close_position(self, symbol: str, reason: str = "手动平仓") -> bool:
        """平仓"""
        if symbol not in self.active_positions:
            logger.warning(f"未找到 {symbol} 持仓信息")
            return False
        
        position = self.active_positions[symbol]
        
        try:
            # 执行平仓（市价单）
            order = await self.exchange.create_market_sell_order(
                symbol=symbol,
                amount=position['size'],
                params={'type': 'future', 'reduceOnly': True}
            )
            
            if order['status'] == 'closed':
                # 计算盈亏
                entry_price = position['entry_price']
                exit_price = order.get('average', 0)
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100 * self.leverage
                pnl_usdt = (exit_price - entry_price) * position['size']
                
                logger.info(f"平仓成功: {symbol}, 入场: {entry_price:.4f}, "
                          f"出场: {exit_price:.4f}, 盈亏: {pnl_pct:.2f}% ({pnl_usdt:.2f}USDT), "
                          f"原因: {reason}")
                
                # 移除持仓记录
                del self.active_positions[symbol]
                self.save_positions()
                
                return True
            else:
                logger.error(f"平仓失败: {symbol}, 订单状态: {order['status']}")
                return False
                
        except Exception as e:
            logger.error(f"平仓异常: {symbol}, 错误: {e}")
            return False
    
    async def check_risk_management(self):
        """风险管理检查"""
        if not self.trading_enabled or not self.active_positions:
            return
        
        try:
            for symbol, position in list(self.active_positions.items()):
                # 获取当前价格
                ticker = await self.exchange.fetch_ticker(symbol)
                current_price = ticker['last']
                
                entry_price = position['entry_price']
                stop_loss_price = position['stop_loss_price']
                take_profit_price = position['take_profit_price']
                
                # 检查止损
                if current_price <= stop_loss_price:
                    logger.warning(f"触发止损: {symbol}, 当前价格: {current_price}, 止损价: {stop_loss_price}")
                    await self.close_position(symbol, "止损")
                    continue
                
                # 检查止盈
                if current_price >= take_profit_price:
                    logger.info(f"触发止盈: {symbol}, 当前价格: {current_price}, 止盈价: {take_profit_price}")
                    await self.close_position(symbol, "止盈")
                    continue
                
        except Exception as e:
            logger.error(f"风险管理检查异常: {e}")
    
    def save_positions(self):
        """保存持仓记录到文件"""
        try:
            with open('active_positions.json', 'w', encoding='utf-8') as f:
                json.dump(self.active_positions, f, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"保存持仓记录失败: {e}")
    
    def load_positions(self):
        """从文件加载持仓记录"""
        try:
            with open('active_positions.json', 'r', encoding='utf-8') as f:
                self.active_positions = json.load(f)
            logger.info(f"加载了 {len(self.active_positions)} 个持仓记录")
        except FileNotFoundError:
            logger.info("未找到持仓记录文件，从空开始")
        except Exception as e:
            logger.error(f"加载持仓记录失败: {e}")
    
    async def handle_trading_signal(self, symbol: str, signal: Dict) -> bool:
        """处理交易信号"""
        if not self.trading_enabled:
            return False
        
        signal_type = signal.get('signal_type')
        
        # 只处理买入信号（做多）
        if signal_type in ['STRONG_BUY', 'BUY']:
            price = signal.get('price', 0)
            timing_value = signal.get('timing_value', 0)
            confidence = signal.get('confidence', 0)
            
            # 记录交易信号
            logger.info(f"收到交易信号: {symbol} {signal_type}, "
                       f"价格: {price}, 时机值: {timing_value:.3f}, 置信度: {confidence:.1f}%")
            
            # 开多仓
            success = await self.open_long_position(symbol, price, signal)
            return success
        
        return False
    
    def get_positions_summary(self) -> Dict:
        """获取持仓摘要"""
        if not self.active_positions:
            return {'total_positions': 0, 'symbols': []}
        
        return {
            'total_positions': len(self.active_positions),
            'symbols': list(self.active_positions.keys()),
            'details': self.active_positions
        }
    
    async def cleanup(self):
        """清理资源"""
        if self.exchange:
            try:
                await self.exchange.close()
                logger.info("交易所连接已关闭")
            except Exception as e:
                logger.error(f"关闭交易所连接失败: {e}")