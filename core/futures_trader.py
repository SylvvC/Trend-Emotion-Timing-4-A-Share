#!/usr/bin/env python3
"""
合约交易模块 - 自动执行买卖信号的合约交易
"""

import ccxt.async_support as ccxt
import asyncio
import logging
import time
from typing import Dict, Optional, List
from decimal import Decimal, ROUND_DOWN
import json
from datetime import datetime
import requests
import hmac
import hashlib
import base64
import urllib.parse

logger = logging.getLogger(__name__)

class DingTalkNotifier:
    """钉钉通知类"""

    def __init__(self, webhook: str = None, secret: str = None):
        self.webhook = webhook
        self.secret = secret

    def gen_dingtalk_signed_url(self, base_url, access_token, secret):
        timestamp = str(round(time.time() * 1000))
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        signed_url = f"{base_url}?access_token={access_token}&timestamp={timestamp}&sign={sign}"
        return signed_url

    def send_trading_notification(self, action: str, symbol: str, details: Dict):
        """发送交易通知"""
        if not self.webhook:
            return

        try:
            # 构建通知内容
            if action == "open_position":
                title = f"🚀 开仓通知 - {symbol}"
                text_lines = [
                    f"## 🚀 **合约开仓成功**",
                    f"**交易对:** {symbol}",
                    f"**方向:** {'做多' if details.get('side') == 'long' else '做空'}",
                    f"**开仓价:** ${details.get('entry_price', 0):.6f}",
                    f"**数量:** {details.get('size', 0)}",
                    f"**杠杆:** {details.get('leverage', 0)}x",
                    f"**仓位价值:** ${details.get('position_value', 0):.2f}",
                    f"**止损价:** ${details.get('stop_loss_price', 0):.6f}",
                    f"**止盈价:** ${details.get('take_profit_price', 0):.6f}",
                    f"**信号强度:** {details.get('signal_strength', 0):.3f}",
                    f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
                ]
            elif action == "martingale_add":
                title = f"🔄 马丁加仓通知 - {symbol}"
                text_lines = [
                    f"## 🔄 **马丁格尔加仓**",
                    f"**交易对:** {symbol}",
                    f"**层级:** 第{details.get('level', 1)}层",
                    f"**加仓价:** ${details.get('add_price', 0):.6f}",
                    f"**加仓量:** {details.get('add_size', 0):.6f}",
                    f"**累计投入:** ${details.get('total_invested', 0):.2f}",
                    f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
                ]
            elif action == "close_position":
                title = f"📈 平仓通知 - {symbol}"
                pnl_emoji = "💰" if details.get('pnl_usdt', 0) > 0 else "💸"
                text_lines = [
                    f"## {pnl_emoji} **合约平仓完成**",
                    f"**交易对:** {symbol}",
                    f"**入场价:** ${details.get('entry_price', 0):.6f}",
                    f"**出场价:** ${details.get('exit_price', 0):.6f}",
                    f"**盈亏:** {details.get('pnl_pct', 0):.2f}% ({details.get('pnl_usdt', 0):.2f}U)",
                    f"**原因:** {details.get('reason', 'unknown')}",
                    f"**持仓时长:** {details.get('duration', 'unknown')}",
                    f"**时间:** {datetime.now().strftime('%H:%M:%S')}"
                ]
            else:
                return

            content = "\n".join(text_lines)
            payload = {
                "msgtype": "markdown",
                "markdown": {"title": title, "text": content}
            }

            # 发送通知
            if self.secret:
                if "access_token=" in self.webhook:
                    access_token = self.webhook.split("access_token=")[1].split("&")[0]
                    base_url = self.webhook.split("?")[0]
                    signed_url = self.gen_dingtalk_signed_url(base_url, access_token, self.secret)
                    resp = requests.post(signed_url, json=payload, timeout=5)
                else:
                    logger.error("[DingTalk] Invalid webhook format for signing")
                    return
            else:
                resp = requests.post(self.webhook, json=payload, timeout=5)

            if resp.status_code >= 300:
                logger.error(f"[DingTalk] HTTP {resp.status_code}: {resp.text}")
            else:
                response_data = resp.json()
                if response_data.get("errcode") != 0:
                    logger.error(f"[DingTalk] API Error: {response_data}")
                else:
                    logger.info(f"[DingTalk] 交易通知发送成功: {action} {symbol}")

        except Exception as e:
            logger.error(f"[DingTalk] 发送通知失败: {e}")

class FuturesTrader:
    """合约交易类 - 负责执行自动化合约交易"""
    
    def __init__(self, api_key: str = None, api_secret: str = None,
                 leverage: int = 20, position_size_usdt: float = 100.0,
                 testnet: bool = False, dingtalk_webhook: str = None,
                 dingtalk_secret: str = None, max_positions: int = None,
                 stop_loss_pct: float = None, take_profit_pct: float = None,
                 enable_martingale: bool = False, martingale_max_levels: int = 3,
                 martingale_multiplier: float = 2.0):
        """
        初始化合约交易器

        Args:
            api_key: 交易所API密钥
            api_secret: 交易所API密文
            leverage: 杠杆倍数，默认20倍
            position_size_usdt: 仓位大小(USDT)，默认100U
            testnet: 是否使用测试网，默认False
            dingtalk_webhook: 钉钉机器人webhook
            dingtalk_secret: 钉钉机器人密钥
            max_positions: 最大持仓数量
            stop_loss_pct: 止损百分比
            take_profit_pct: 止盈百分比
            enable_martingale: 是否启用马丁格尔策略
            martingale_max_levels: 马丁最大层数（默认3层，总共4次开仓）
            martingale_multiplier: 马丁递增倍率（默认2.0）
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
        self.risk_management_task = None  # 风险管理后台任务
        
        # 风控参数 - 可配置，如果未提供则使用默认值
        self.max_positions = max_positions if max_positions is not None else 5  # 最大同时持仓数量
        self.stop_loss_pct = stop_loss_pct if stop_loss_pct is not None else 0.03  # 止损百分比 3%
        self.take_profit_pct = take_profit_pct if take_profit_pct is not None else 0.08  # 止盈百分比 8%

        # 马丁格尔策略参数
        self.enable_martingale = enable_martingale
        self.martingale_max_levels = martingale_max_levels
        self.martingale_multiplier = martingale_multiplier

        # 挂单设置
        self.use_limit_orders = True  # 优先使用挂单减少手续费
        self.price_offset_pct = 0.001  # 挂单价格偏移 0.1%

        # 钉钉通知
        self.dingtalk = DingTalkNotifier(dingtalk_webhook, dingtalk_secret)

        logger.info(f"合约交易器初始化: 杠杆{leverage}x, 仓位{position_size_usdt}USDT, 测试网: {testnet}")
        logger.info(f"风控参数: 最大持仓{self.max_positions}个, 止损{self.stop_loss_pct*100:.1f}%, 止盈{self.take_profit_pct*100:.1f}%")
        if dingtalk_webhook:
            logger.info("✅ 钉钉交易通知已启用")
    
    async def test_network_connectivity(self):
        """测试网络连接"""
        import aiohttp
        import asyncio

        logger.info("🔍 开始网络连接诊断...")

        # 尝试导入代理设置
        try:
            from config import HTTP_PROXY, HTTPS_PROXY
            proxy_url = HTTP_PROXY
            logger.info(f"🌐 使用代理: {proxy_url}")
        except ImportError:
            proxy_url = None
            logger.info("🌐 未配置代理")

        # 测试URL列表
        test_urls = [
            "https://api.binance.com/api/v3/ping",
            "https://fapi.binance.com/fapi/v1/ping",
            "https://testnet.binancefuture.com/fapi/v1/ping"
        ]

        # 配置连接器
        connector = aiohttp.TCPConnector(ssl=False)
        timeout = aiohttp.ClientTimeout(total=10)

        async with aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            trust_env=True  # 使用环境变量代理
        ) as session:
            for url in test_urls:
                try:
                    # 为每个请求使用代理
                    request_kwargs = {}
                    if proxy_url:
                        request_kwargs['proxy'] = proxy_url

                    async with session.get(url, **request_kwargs) as response:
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

            # 导入代理设置
            try:
                from config import HTTP_PROXY
                proxy_url = HTTP_PROXY
                logger.info(f"🌐 使用代理: {proxy_url}")
            except ImportError:
                proxy_url = None

            # 配置选项
            exchange_config = {
                'apiKey': self.api_key,
                'secret': self.api_secret,
                'sandbox': self.testnet,
                'enableRateLimit': True,
                'timeout': 30000,
                'options': {
                    'defaultType': 'future',
                },
            }

            # 添加代理配置
            if proxy_url:
                exchange_config['aiohttp_proxy'] = proxy_url
            
            if self.testnet:
                logger.info("🧪 使用币安测试网")
            else:
                logger.info("🌐 使用币安合约生产环境")
            
            # 创建交易所实例
            self.exchange = ccxt.binance(exchange_config)
            
            logger.info("正在验证API连接...")
            
            # 尝试多种连接方式 - 仅测试基本连接
            connection_methods = [
                ("服务器时间", self.exchange.fetch_time),
                ("合约账户信息", self.exchange.fapiPrivateV2GetAccount),  # 使用v2端点
            ]
            
            success_count = 0
            for method_name, method in connection_methods:
                try:
                    logger.info(f"测试 {method_name}...")
                    result = await method()
                    logger.info(f"✅ {method_name} - 成功")
                    success_count += 1
                    
                    # 如果是账户信息，显示详情
                    if method_name == "合约账户信息" and isinstance(result, dict):
                        # 查找USDT余额
                        usdt_balance = 0
                        if 'assets' in result:
                            for asset in result['assets']:
                                if asset.get('asset') == 'USDT':
                                    usdt_balance = float(asset.get('walletBalance', 0))
                                    break
                        elif 'totalWalletBalance' in result:
                            usdt_balance = float(result.get('totalWalletBalance', 0))

                        logger.info(f"   合约USDT余额: {usdt_balance:.2f}")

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

                # 加载持仓信息
                await self.load_positions()

                self.trading_enabled = True

                # 启动风险管理后台任务
                self.risk_management_task = asyncio.create_task(self.risk_management_loop())
                logger.info("✅ 风险管理后台任务已启动")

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

        # 🔒 实盘安全检查：获取当前市场价格并对比
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            current_price = ticker['last']
            price_diff_pct = abs(price - current_price) / current_price * 100

            if price_diff_pct > 0.5:  # 如果价格偏差超过0.5%，拒绝交易
                logger.error(f"🚨 价格偏差过大！信号价格: {price}, 市场价格: {current_price}, "
                          f"偏差: {price_diff_pct:.2f}%，拒绝开仓")
                return False

            logger.info(f"✅ 价格检查通过，信号价格: {price}, 市场价格: {current_price}, "
                       f"偏差: {price_diff_pct:.2f}%")

            # 使用市场价格而非信号价格
            price = current_price

        except Exception as e:
            logger.error(f"❌ 获取市场价格失败: {e}，拒绝开仓")
            return False
        
        try:
            # 设置杠杆
            await self.set_leverage(symbol, self.leverage)

            # 计算仓位大小
            quantity = self.calculate_position_size(price)

            logger.info(f"准备开多仓: {symbol}, 价格: {price}, 数量: {quantity}")
            logger.info(f"💰 预计使用保证金: {self.position_size_usdt / self.leverage:.2f} USDT")
            logger.info(f"⚠️ 这是实盘交易！将使用真实资金")

            # 优先使用挂单开仓（减少手续费）
            order = None
            order_success = False

            if self.use_limit_orders:
                try:
                    # 计算挂单价格（稍微低于市价）
                    limit_price = price * (1 - self.price_offset_pct)

                    logger.info(f"尝试挂单开仓: {symbol}, 挂单价: {limit_price:.6f}")

                    # 执行限价单
                    order = await self.exchange.create_limit_buy_order(
                        symbol=symbol,
                        amount=quantity,
                        price=limit_price,
                        params={'type': 'future'}
                    )

                    # 等待挂单成交（最多等待30秒）
                    for i in range(6):  # 30秒/5秒 = 6次
                        await asyncio.sleep(5)
                        order_status = await self.exchange.fetch_order(order['id'], symbol)

                        if order_status['status'] == 'closed':
                            order = order_status
                            order_success = True
                            logger.info(f"✅ 挂单成交: {symbol}")
                            break
                        elif order_status['status'] == 'canceled':
                            logger.warning(f"⚠️ 挂单被取消: {symbol}")
                            break

                    # 如果挂单未成交，取消后改用市价单
                    if not order_success and order['status'] == 'open':
                        logger.warning(f"⚠️ 挂单超时未成交，取消后改用市价单: {symbol}")
                        try:
                            await self.exchange.cancel_order(order['id'], symbol)
                        except Exception as cancel_error:
                            logger.error(f"取消挂单失败: {cancel_error}")

                except Exception as limit_error:
                    logger.warning(f"⚠️ 挂单失败，改用市价单: {limit_error}")

            # 如果挂单失败或未成交，使用市价单
            if not order_success:
                logger.info(f"执行市价开仓: {symbol}")
                order = await self.exchange.create_market_buy_order(
                    symbol=symbol,
                    amount=quantity,
                    params={'type': 'future'}
                )
            
            if order['status'] == 'closed':
                # 安全获取订单价格
                entry_price = self._safe_float(order.get('average', price), price)

                # 记录持仓信息 - 使用安全的数值转换
                position_info = {
                    'symbol': str(symbol),
                    'side': 'long',
                    'size': self._safe_float(quantity),
                    'entry_price': entry_price,
                    'leverage': self._safe_int(self.leverage),
                    'open_time': datetime.now().isoformat(),
                    'signal_info': signal_info if isinstance(signal_info, dict) else {},
                    'order_id': str(order.get('id', '')),
                    'stop_loss_price': self._safe_float(entry_price * (1 - self.stop_loss_pct)),
                    'take_profit_price': self._safe_float(entry_price * (1 + self.take_profit_pct))
                }

                # 如果启用马丁格尔策略，初始化马丁字段
                if self.enable_martingale:
                    position_value = self._safe_float(quantity * entry_price)
                    position_info.update({
                        'is_martingale': True,
                        'martingale_level': 1,
                        'martingale_history': [{
                            'level': 1,
                            'size': self._safe_float(quantity),
                            'price': entry_price,
                            'time': datetime.now().isoformat(),
                            'order_id': str(order.get('id', '')),
                            'invested_usdt': position_value
                        }],
                        'base_position_size': self.position_size_usdt,
                        'total_invested_usdt': position_value
                    })
                else:
                    position_info.update({
                        'is_martingale': False
                    })
                
                self.active_positions[symbol] = position_info
                
                # 保存持仓记录
                await self.save_positions()
                
                logger.info(f"开多仓成功: {symbol}, 入场价: {order.get('average', price):.4f}, "
                          f"数量: {quantity}, 订单ID: {order['id']}")

                # 发送钉钉开仓通知
                position_value = quantity * price
                signal_strength = signal_info.get('timing_indicator', 0)
                self.dingtalk.send_trading_notification("open_position", symbol, {
                    'side': 'long',
                    'entry_price': order.get('average', price),
                    'size': quantity,
                    'leverage': self.leverage,
                    'position_value': position_value,
                    'stop_loss_price': price * (1 - self.stop_loss_pct),
                    'take_profit_price': price * (1 + self.take_profit_pct),
                    'signal_strength': signal_strength
                })

                return True
            else:
                logger.error(f"开仓失败: {symbol}, 订单状态: {order['status']}")
                return False
                
        except Exception as e:
            logger.error(f"开多仓异常: {symbol}, 错误: {e}")
            return False

    async def open_short_position(self, symbol: str, price: float, signal_info: Dict) -> bool:
        """开空仓"""
        if not self.trading_enabled:
            logger.warning("交易功能未启用，跳过开仓(做空)")
            return False

        if symbol in self.active_positions:
            logger.info(f"已有 {symbol} 持仓，跳过开仓(做空)")
            return False

        if len(self.active_positions) >= self.max_positions:
            logger.warning(f"已达到最大持仓数 {self.max_positions}，跳过开仓(做空)")
            return False

        # 安全价格检查
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            current_price = ticker['last']
            price_diff_pct = abs(price - current_price) / max(current_price, 1e-9) * 100
            if price_diff_pct > 0.5:
                logger.error(f"🚨 价格偏差过大！信号价: {price}, 市场价格: {current_price}, 偏差: {price_diff_pct:.2f}%，拒绝开仓(做空)")
                return False
            logger.info(f"✅ 价格检查通过(做空)，信号价: {price}, 市场价格: {current_price}, 偏差: {price_diff_pct:.2f}%")
            price = current_price
        except Exception as e:
            logger.error(f"❌ 获取市场价格失败(做空): {e}，拒绝开仓")
            return False

        try:
            await self.set_leverage(symbol, self.leverage)

            quantity = self.calculate_position_size(price)
            logger.info(f"准备开空仓: {symbol}, 价格: {price}, 数量: {quantity}")

            order = None
            order_success = False

            if self.use_limit_orders:
                try:
                    # 做空限价单通常略高于市价
                    limit_price = price * (1 + self.price_offset_pct)
                    logger.info(f"尝试挂单开空: {symbol}, 挂单价: {limit_price:.6f}")
                    order = await self.exchange.create_limit_sell_order(
                        symbol=symbol,
                        amount=quantity,
                        price=limit_price,
                        params={'type': 'future'}
                    )
                    for _ in range(6):
                        await asyncio.sleep(5)
                        order_status = await self.exchange.fetch_order(order['id'], symbol)
                        if order_status['status'] == 'closed':
                            order = order_status
                            order_success = True
                            logger.info(f"✓ 挂单成交(做空): {symbol}")
                            break
                        elif order_status['status'] == 'canceled':
                            logger.warning(f"⚠️ 挂单被取消(做空): {symbol}")
                            break
                    if not order_success and order and order.get('status') == 'open':
                        logger.warning(f"⚠️ 挂单超时未成交，取消后改用市价单(做空): {symbol}")
                        try:
                            await self.exchange.cancel_order(order['id'], symbol)
                        except Exception as cancel_error:
                            logger.warning(f"取消挂单失败(做空): {symbol} - {cancel_error}")
                except Exception as limit_error:
                    logger.warning(f"限价单失败(做空)，改用市价单: {symbol} - {limit_error}")

            if not order_success:
                order = await self.exchange.create_market_sell_order(
                    symbol=symbol,
                    amount=quantity,
                    params={'type': 'future'}
                )

            if order and order.get('status') == 'closed':
                entry_price = self._safe_float(order.get('average', price), price)
                position_value = self._safe_float(quantity * entry_price)

                # 做空的止损在上方，止盈在下方
                stop_loss_price = self._safe_float(entry_price * (1 + self.stop_loss_pct))
                take_profit_price = self._safe_float(entry_price * (1 - self.take_profit_pct))

                position_info = {
                    'symbol': str(symbol),
                    'side': 'short',
                    'size': self._safe_float(quantity),
                    'entry_price': entry_price,
                    'leverage': self._safe_int(self.leverage),
                    'open_time': datetime.now().isoformat(),
                    'signal_info': signal_info if isinstance(signal_info, dict) else {},
                    'order_id': str(order.get('id', '')),
                    'stop_loss_price': stop_loss_price,
                    'take_profit_price': take_profit_price
                }

                # 如果启用马丁格尔策略，初始化马丁字段
                if self.enable_martingale:
                    position_info.update({
                        'is_martingale': True,
                        'martingale_level': 1,
                        'martingale_history': [{
                            'level': 1,
                            'size': self._safe_float(quantity),
                            'price': entry_price,
                            'time': datetime.now().isoformat(),
                            'order_id': str(order.get('id', '')),
                            'invested_usdt': position_value
                        }],
                        'base_position_size': self.position_size_usdt,
                        'total_invested_usdt': position_value
                    })
                else:
                    position_info.update({
                        'is_martingale': False
                    })

                self.active_positions[symbol] = position_info
                await self.save_positions()

                logger.info(f"开空仓成功: {symbol}, 入场价: {entry_price:.4f}, 数量: {quantity}, 订单ID: {order['id']}")

                signal_strength = signal_info.get('timing_indicator', 0)
                self.dingtalk.send_trading_notification("open_position", symbol, {
                    'side': 'short',
                    'entry_price': entry_price,
                    'size': quantity,
                    'leverage': self.leverage,
                    'position_value': position_value,
                    'stop_loss_price': stop_loss_price,
                    'take_profit_price': take_profit_price,
                    'signal_strength': signal_strength
                })

                return True
            else:
                logger.error(f"开仓失败(做空): {symbol}, 订单状态: {order.get('status')}")
                return False

        except Exception as e:
            logger.error(f"开空仓异常: {symbol}, 错误: {e}")
            return False
    
    async def close_position(self, symbol: str, reason: str = "手动平仓") -> bool:
        """平仓"""
        if symbol not in self.active_positions:
            logger.warning(f"未找到 {symbol} 持仓信息")
            return False
        
        position = self.active_positions[symbol]
        
        try:
            # 执行平仓（根据方向选择买/卖，reduceOnly）
            if position.get('side') == 'short':
                order = await self.exchange.create_market_buy_order(
                    symbol=symbol,
                    amount=position['size'],
                    params={'type': 'future', 'reduceOnly': True}
                )
            else:
                order = await self.exchange.create_market_sell_order(
                    symbol=symbol,
                    amount=position['size'],
                    params={'type': 'future', 'reduceOnly': True}
                )
            
            if order['status'] == 'closed':
                # 计算盈亏
                entry_price = position['entry_price']
                exit_price = order.get('average', 0)
                if position.get('side') == 'short':
                    pnl_pct = ((entry_price - exit_price) / entry_price) * 100 * self.leverage
                    pnl_usdt = (entry_price - exit_price) * position['size']
                else:
                    pnl_pct = ((exit_price - entry_price) / entry_price) * 100 * self.leverage
                    pnl_usdt = (exit_price - entry_price) * position['size']
                
                logger.info(f"平仓成功: {symbol}, 入场: {entry_price:.4f}, "
                          f"出场: {exit_price:.4f}, 盈亏: {pnl_pct:.2f}% ({pnl_usdt:.2f}USDT), "
                          f"原因: {reason}")

                # 计算持仓时长
                open_time = datetime.fromisoformat(position.get('open_time', datetime.now().isoformat()))
                duration = datetime.now() - open_time
                duration_str = f"{duration.seconds // 3600}h {(duration.seconds % 3600) // 60}m"

                # 发送钉钉平仓通知
                self.dingtalk.send_trading_notification("close_position", symbol, {
                    'entry_price': entry_price,
                    'exit_price': exit_price,
                    'pnl_pct': pnl_pct,
                    'pnl_usdt': pnl_usdt,
                    'reason': reason,
                    'duration': duration_str
                })

                # 移除持仓记录
                del self.active_positions[symbol]
                await self.save_positions()

                return True
            else:
                logger.error(f"平仓失败: {symbol}, 订单状态: {order['status']}")
                return False
                
        except Exception as e:
            logger.error(f"平仓异常: {symbol}, 错误: {e}")
            return False
    
    async def sync_positions_with_exchange(self):
        """同步交易所实际持仓 - 检测手动平仓和部分平仓"""
        if not self.trading_enabled or not self.exchange:
            return

        try:
            # 获取交易所实际持仓（使用v2端点）
            exchange_positions = await self.exchange.fapiPrivateV2GetPositionRisk()

            # 构建实际持仓字典 {symbol: {size, side, ...}}
            actual_positions = {}
            for pos in exchange_positions:
                symbol = pos.get('symbol')
                position_amt = self._safe_float(pos.get('positionAmt', 0))

                # 跳过空仓
                if abs(position_amt) < 1e-8:
                    continue

                # 判断方向
                side = 'long' if position_amt > 0 else 'short'
                actual_positions[symbol] = {
                    'size': abs(position_amt),
                    'side': side,
                    'entry_price': self._safe_float(pos.get('entryPrice', 0)),
                    'unrealized_pnl': self._safe_float(pos.get('unRealizedProfit', 0)),
                    'leverage': self._safe_int(pos.get('leverage', self.leverage))
                }

            # 比对本地持仓与实际持仓
            local_symbols = set(self.active_positions.keys())
            actual_symbols = set(actual_positions.keys())

            # 1. 检测已被手动平仓的持仓
            closed_manually = local_symbols - actual_symbols
            for symbol in closed_manually:
                logger.warning(f"🔍 检测到手动平仓: {symbol}, 从本地移除")
                del self.active_positions[symbol]
                await self.save_positions()

            # 2. 检测部分平仓（数量不匹配）
            for symbol in local_symbols & actual_symbols:
                local_pos = self.active_positions[symbol]
                actual_pos = actual_positions[symbol]

                local_size = self._safe_float(local_pos.get('size', 0))
                actual_size = actual_pos['size']

                # 如果实际持仓小于本地记录（容忍0.1%误差）
                if actual_size < local_size * 0.999:
                    logger.warning(f"🔍 检测到部分平仓: {symbol}, 本地:{local_size}, 实际:{actual_size}")

                    # 更新本地持仓数量
                    local_pos['size'] = actual_size

                    # 如果是马丁持仓，需要调整历史记录（按比例缩减）
                    if local_pos.get('is_martingale', False):
                        scale_factor = actual_size / local_size
                        history = local_pos.get('martingale_history', [])
                        for trade in history:
                            trade['size'] = self._safe_float(trade.get('size', 0) * scale_factor)
                        local_pos['total_invested_usdt'] = self._safe_float(
                            local_pos.get('total_invested_usdt', 0) * scale_factor
                        )

                    await self.save_positions()
                    logger.info(f"✅ {symbol} 持仓已同步: {actual_size}")

            # 3. 检测交易所有但本地没有的持仓（可能是手动开的）
            opened_manually = actual_symbols - local_symbols
            if opened_manually:
                logger.info(f"ℹ️  发现手动开仓: {', '.join(opened_manually)}, 不纳入自动管理")

            logger.debug(f"持仓同步完成: 本地{len(self.active_positions)}个, 实际{len(actual_positions)}个")

        except Exception as e:
            logger.error(f"同步持仓失败: {e}")

    async def check_risk_management(self):
        """风险管理检查 - 增强数据安全性"""
        if not self.trading_enabled or not self.active_positions:
            return

        try:
            for symbol, position in list(self.active_positions.items()):
                try:
                    # 获取当前价格
                    ticker = await self.exchange.fetch_ticker(symbol)
                    current_price = self._safe_float(ticker.get('last', 0))

                    if current_price <= 0:
                        logger.warning(f"获取到无效价格: {symbol}, 价格: {current_price}, 跳过风险检查")
                        continue

                    # 安全获取持仓信息
                    entry_price = self._safe_float(position.get('entry_price', 0))
                    stop_loss_price = self._safe_float(position.get('stop_loss_price', 0))
                    take_profit_price = self._safe_float(position.get('take_profit_price', 0))

                    # 验证价格数据的合理性
                    if entry_price <= 0 or stop_loss_price <= 0 or take_profit_price <= 0:
                        logger.error(f"持仓价格数据异常: {symbol}, 入场:{entry_price}, 止损:{stop_loss_price}, 止盈:{take_profit_price}")
                        continue

                    # 检查价格逻辑合理性（多头: 止损<入场<止盈；空头: 止盈<入场<止损）
                    position_side = str(position.get('side', 'long')).lower()
                    if position_side == 'short':
                        if stop_loss_price <= entry_price or take_profit_price >= entry_price:
                            logger.error(f"价格逻辑异常(空头): {symbol}, 入场:{entry_price}, 止损:{stop_loss_price}, 止盈:{take_profit_price}")
                            continue
                    else:
                        if stop_loss_price >= entry_price or take_profit_price <= entry_price:
                            logger.error(f"价格逻辑异常(多头): {symbol}, 入场:{entry_price}, 止损:{stop_loss_price}, 止盈:{take_profit_price}")
                            continue

                    # 检查止损/止盈触发（根据方向不同比较符不同）
                    if position_side == 'short':
                        # 空头：价格上行触发止损，价格下行触发止盈
                        if current_price >= stop_loss_price:
                            logger.warning(f"触发止损(空头): {symbol}, 当前价格: {current_price:.6f}, 止损价: {stop_loss_price:.6f}")
                            await self.close_position(symbol, "止损")
                            continue
                        if current_price <= take_profit_price:
                            logger.info(f"触发止盈(空头): {symbol}, 当前价格: {current_price:.6f}, 止盈价: {take_profit_price:.6f}")
                            await self.close_position(symbol, "止盈")
                            continue
                    else:
                        # 多头：价格下行触发止损，价格上行触发止盈
                        if current_price <= stop_loss_price:
                            logger.warning(f"触发止损(多头): {symbol}, 当前价格: {current_price:.6f}, 止损价: {stop_loss_price:.6f}")
                            await self.close_position(symbol, "止损")
                            continue
                        if current_price >= take_profit_price:
                            logger.info(f"触发止盈(多头): {symbol}, 当前价格: {current_price:.6f}, 止盈价: {take_profit_price:.6f}")
                            await self.close_position(symbol, "止盈")
                            continue

                except Exception as position_error:
                    logger.error(f"检查持仓风险失败: {symbol} - {position_error}")
                    continue

        except Exception as e:
            logger.error(f"风险管理检查异常: {e}")

    async def risk_management_loop(self, sync_interval: int = 60, risk_check_interval: int = 10):
        """
        风险管理后台循环任务

        Args:
            sync_interval: 持仓同步间隔（秒），默认60秒
            risk_check_interval: 止损止盈检查间隔（秒），默认10秒
        """
        if not self.trading_enabled:
            logger.info("交易未启用，跳过风险管理循环")
            return

        logger.info(f"🔄 风险管理循环已启动 - 持仓同步:{sync_interval}s, 风险检查:{risk_check_interval}s")

        last_sync_time = 0
        last_risk_check_time = 0

        try:
            while self.trading_enabled:
                current_time = asyncio.get_event_loop().time()

                # 定期同步持仓
                if current_time - last_sync_time >= sync_interval:
                    try:
                        await self.sync_positions_with_exchange()
                        last_sync_time = current_time
                    except Exception as sync_error:
                        logger.error(f"持仓同步失败: {sync_error}")

                # 更频繁地检查止损止盈
                if current_time - last_risk_check_time >= risk_check_interval:
                    try:
                        await self.check_risk_management()
                        last_risk_check_time = current_time
                    except Exception as risk_error:
                        logger.error(f"风险检查失败: {risk_error}")

                # 短暂休眠，避免CPU占用过高
                await asyncio.sleep(1)

        except asyncio.CancelledError:
            logger.info("风险管理循环已取消")
        except Exception as e:
            logger.error(f"风险管理循环异常: {e}")

    async def save_positions(self):
        """保存持仓信息到Redis - 增强数据安全性"""
        try:
            if not hasattr(self, 'redis_client') or not self.redis_client:
                # 初始化Redis连接
                import redis.asyncio as redis
                from config import signal_db
                self.redis_client = await redis.from_url(signal_db)

            # 验证和清理持仓数据
            sanitized_positions = {}
            for symbol, position in self.active_positions.items():
                try:
                    # 验证必要字段存在且为有效数值
                    sanitized_position = {
                        'symbol': str(symbol),
                        'side': str(position.get('side', 'long')),
                        'size': self._safe_float(position.get('size', 0)),
                        'entry_price': self._safe_float(position.get('entry_price', 0)),
                        'leverage': self._safe_int(position.get('leverage', self.leverage)),
                        'open_time': str(position.get('open_time', datetime.now().isoformat())),
                        'signal_info': position.get('signal_info', {}),
                        'order_id': str(position.get('order_id', '')),
                        'stop_loss_price': self._safe_float(position.get('stop_loss_price', 0)),
                        'take_profit_price': self._safe_float(position.get('take_profit_price', 0))
                    }

                    # 验证关键数值的合理性
                    if (sanitized_position['size'] > 0 and
                        sanitized_position['entry_price'] > 0 and
                        sanitized_position['stop_loss_price'] > 0 and
                        sanitized_position['take_profit_price'] > 0):
                        sanitized_positions[symbol] = sanitized_position
                    else:
                        logger.error(f"持仓数据验证失败，跳过保存: {symbol} - 包含无效数值")

                except Exception as pos_error:
                    logger.error(f"处理持仓数据失败: {symbol} - {pos_error}")
                    continue

            # 保存验证后的持仓到Redis (7天过期)
            positions_key = "tet:futures:active_positions"
            positions_data = {
                'positions': sanitized_positions,
                'saved_at': datetime.now().isoformat(),
                'version': '1.0'
            }

            await self.redis_client.setex(
                positions_key, 604800, json.dumps(positions_data, ensure_ascii=False, indent=2)
            )

            logger.debug(f"持仓信息已安全保存到Redis，共{len(sanitized_positions)}个持仓")

        except Exception as e:
            logger.error(f"保存持仓信息到Redis失败: {e}")
            # 安全失败：不中断程序，但记录错误

    async def load_positions(self):
        """从Redis安全加载持仓信息 - 增强数据验证"""
        try:
            if not hasattr(self, 'redis_client') or not self.redis_client:
                # 初始化Redis连接
                import redis.asyncio as redis
                from config import signal_db
                self.redis_client = await redis.from_url(signal_db)

            # 从Redis加载活跃持仓
            positions_key = "tet:futures:active_positions"
            cached_data = await self.redis_client.get(positions_key)

            if cached_data:
                try:
                    # 解析JSON数据
                    data = json.loads(cached_data)

                    # 兼容旧格式和新格式
                    if isinstance(data, dict) and 'positions' in data:
                        # 新格式：包含版本和时间戳
                        positions_data = data['positions']
                        saved_at = data.get('saved_at', 'unknown')
                        logger.info(f"加载持仓数据版本: {data.get('version', 'unknown')}, 保存时间: {saved_at}")
                    else:
                        # 旧格式：直接是持仓字典
                        positions_data = data
                        logger.info("检测到旧格式持仓数据")

                    # 验证和重建持仓数据
                    validated_positions = {}
                    for symbol, position in positions_data.items():
                        try:
                            # 验证关键字段
                            validated_position = {
                                'symbol': str(symbol),
                                'side': str(position.get('side', 'long')),
                                'size': self._safe_float(position.get('size', 0)),
                                'entry_price': self._safe_float(position.get('entry_price', 0)),
                                'leverage': self._safe_int(position.get('leverage', self.leverage)),
                                'open_time': str(position.get('open_time', datetime.now().isoformat())),
                                'signal_info': position.get('signal_info', {}),
                                'order_id': str(position.get('order_id', '')),
                                'stop_loss_price': self._safe_float(position.get('stop_loss_price', 0)),
                                'take_profit_price': self._safe_float(position.get('take_profit_price', 0))
                            }

                            # 验证数值合理性
                            if (validated_position['size'] > 0 and
                                validated_position['entry_price'] > 0 and
                                validated_position['stop_loss_price'] > 0 and
                                validated_position['take_profit_price'] > 0):
                                validated_positions[symbol] = validated_position
                                logger.debug(f"验证持仓数据成功: {symbol}")
                            else:
                                logger.warning(f"持仓数据验证失败，跳过加载: {symbol} - 包含无效数值")

                        except Exception as pos_error:
                            logger.error(f"验证持仓数据失败: {symbol} - {pos_error}")
                            continue

                    self.active_positions = validated_positions
                    logger.info(f"从Redis安全加载持仓信息成功，当前有{len(self.active_positions)}个有效持仓")

                except json.JSONDecodeError as json_error:
                    logger.error(f"持仓数据JSON解析失败: {json_error}")
                    self.active_positions = {}
                except Exception as parse_error:
                    logger.error(f"持仓数据解析失败: {parse_error}")
                    self.active_positions = {}
            else:
                logger.info("Redis中未找到持仓信息，使用空持仓")
                self.active_positions = {}

        except Exception as e:
            logger.error(f"从Redis加载持仓信息失败: {e}")
            self.active_positions = {}
            # 安全失败：确保有一个空的持仓字典

    def _safe_float(self, value, default=0.0):
        """安全转换为浮点数，处理异常值"""
        try:
            if value is None:
                return default

            # 转换为浮点数
            result = float(value)

            # 检查是否为有效数值
            if not (result == result):  # 检查NaN
                logger.warning(f"检测到NaN值，使用默认值: {default}")
                return default

            if result == float('inf') or result == float('-inf'):
                logger.warning(f"检测到无穷大值，使用默认值: {default}")
                return default

            # 检查是否为合理范围（避免极端值）
            if abs(result) > 1e10:  # 100亿，防止极端大数值
                logger.warning(f"检测到极端数值: {result}，使用默认值: {default}")
                return default

            return result

        except (ValueError, TypeError, OverflowError) as e:
            logger.warning(f"数值转换失败: {value} -> {e}，使用默认值: {default}")
            return default

    def _safe_int(self, value, default=1):
        """安全转换为整数，处理异常值"""
        try:
            if value is None:
                return default

            result = int(float(value))  # 先转float再转int，处理字符串数字

            # 检查合理范围
            if result <= 0 or result > 1000:  # 杠杆倍数合理范围
                logger.warning(f"检测到不合理整数值: {result}，使用默认值: {default}")
                return default

            return result

        except (ValueError, TypeError, OverflowError) as e:
            logger.warning(f"整数转换失败: {value} -> {e}，使用默认值: {default}")
            return default
    
    async def handle_trading_signal(self, symbol: str, signal: Dict) -> bool:
        """处理交易信号"""
        if not self.trading_enabled:
            return False

        signal_type = signal.get('signal_type')

        # 只处理买入信号（做多）
        if signal_type in ['STRONG_BUY']:
            price = signal.get('price', 0)
            timing_value = signal.get('timing_value', 0)
            confidence = signal.get('confidence', 0)

            # 记录交易信号
            logger.info(f"收到交易信号: {symbol} {signal_type}, "
                       f"价格: {price}, 时机值: {timing_value:.3f}, 置信度: {confidence:.1f}%")

            # 检查是否已有持仓
            if symbol not in self.active_positions:
                # 正常开仓
                success = await self.open_long_position(symbol, price, signal)
                return success
            else:
                # 如果启用马丁策略且已有持仓，尝试马丁加仓
                if self.enable_martingale:
                    success = await self.handle_martingale_signal(symbol, signal)
                    return success
                else:
                    # 原逻辑：已有持仓时跳过
                    logger.info(f"已有 {symbol} 持仓，跳过开仓")
                    return False

        # 处理卖出信号（做空）
        if signal_type in ['STRONG_SELL']:
            price = signal.get('price', 0)
            timing_value = signal.get('timing_value', 0)
            confidence = signal.get('confidence', 0)

            logger.info(f"收到交易信号: {symbol} {signal_type}, 价格: {price}, 时机值: {timing_value:.3f}, 置信度: {confidence:.1f}%")

            if symbol not in self.active_positions:
                success = await self.open_short_position(symbol, price, signal)
                return success
            else:
                # 如果启用马丁策略且已有持仓，尝试马丁加仓
                if self.enable_martingale:
                    success = await self.handle_martingale_signal(symbol, signal)
                    return success
                else:
                    # 原逻辑：已有持仓时跳过
                    logger.info(f"已有 {symbol} 持仓，跳过开仓(做空)")
                    return False

        return False

    # ==================== 马丁格尔策略方法 ====================

    async def handle_martingale_signal(self, symbol: str, signal: Dict) -> bool:
        """处理马丁格尔信号 - 优化版"""
        try:
            position = self.active_positions.get(symbol)
            if not position:
                logger.error(f"马丁加仓失败: {symbol} 没有活跃持仓")
                return False

            # 检查是否可以加仓
            if not self.can_add_martingale_level(symbol):
                logger.info(f"马丁加仓跳过: {symbol} 已达到最大层数或不满足条件")
                return False

            # 🔥 新增：检查价格触发条件
            if not await self.should_trigger_martingale(symbol, signal):
                logger.debug(f"马丁加仓跳过: {symbol} 价格未达到触发条件")
                return False

            # 执行马丁加仓
            success = await self.add_martingale_position(symbol, signal)
            return success

        except Exception as e:
            logger.error(f"马丁信号处理失败: {symbol} - {e}")
            return False

    async def should_trigger_martingale(self, symbol: str, signal: Dict) -> bool:
        """
        检查是否应该触发马丁加仓

        触发条件：
        1. 价格回撤达到一定比例（递增：2%, 4%, 6%...）
        2. 距离上次加仓时间足够长（5分钟）
        3. 总投入未超过限制
        """
        try:
            position = self.active_positions.get(symbol)
            if not position:
                return False

            # 获取当前价格
            current_price = self._safe_float(signal.get('price', 0))
            if current_price <= 0:
                ticker = await self.exchange.fetch_ticker(symbol)
                current_price = self._safe_float(ticker.get('last', 0))

            if current_price <= 0:
                logger.error(f"{symbol}: 无法获取有效价格")
                return False

            # 1. 价格回撤检查（基于保证金亏损）
            entry_price = position.get('entry_price', 0)
            side = str(position.get('side', 'long')).lower()
            current_level = position.get('martingale_level', 1)
            leverage = position.get('leverage', self.leverage)

            # 计算价格回撤比例
            if side == 'long':
                price_change_pct = (entry_price - current_price) / entry_price if entry_price > 0 else 0
            else:  # short
                price_change_pct = (current_price - entry_price) / entry_price if entry_price > 0 else 0

            # 🔥 关键修改：计算实际保证金亏损（包含杠杆）
            margin_loss_pct = price_change_pct * leverage

            # 动态触发阈值（基于保证金亏损）：
            # 第1层: 10%保证金亏损 (20倍杠杆下约0.5%价格回撤)
            # 第2层: 15%保证金亏损 (20倍杠杆下约0.75%价格回撤)
            # 第3层: 20%保证金亏损 (20倍杠杆下约1%价格回撤)
            base_margin_loss_threshold = 0.10  # 10%保证金亏损作为基准
            min_margin_loss_required = base_margin_loss_threshold + (current_level - 1) * 0.05

            if margin_loss_pct < min_margin_loss_required:
                logger.debug(f"{symbol}: 保证金亏损{margin_loss_pct:.2%}(价格回撤{price_change_pct:.2%})未达到马丁触发阈值{min_margin_loss_required:.2%}")
                return False

            logger.info(f"{symbol}: 保证金亏损{margin_loss_pct:.2%}已达到马丁触发阈值{min_margin_loss_required:.2%} ✓ "
                       f"(价格回撤{price_change_pct:.2%}, {leverage}x杠杆)")

            # 2. 时间间隔检查（防止频繁加仓）
            last_martingale_time = position.get('last_martingale_time')
            if last_martingale_time:
                from datetime import datetime, timedelta
                if isinstance(last_martingale_time, str):
                    last_martingale_time = datetime.fromisoformat(last_martingale_time)

                time_since_last = (datetime.now() - last_martingale_time).total_seconds()
                min_interval = 300  # 5分钟

                if time_since_last < min_interval:
                    logger.debug(f"{symbol}: 距离上次马丁加仓仅{time_since_last:.0f}秒，需要{min_interval}秒")
                    return False

                logger.info(f"{symbol}: 距离上次马丁加仓{time_since_last:.0f}秒，满足时间间隔 ✓")

            # 3. 总投入限制检查
            total_invested = position.get('total_invested_usdt', 0)
            base_size = position.get('base_position_size', self.position_size_usdt)

            # 计算理论最大投入：sum(base * multiplier^i) for i=0 to max_levels
            # 例如：100 + 200 + 400 + 800 = 1500U (multiplier=2, max_levels=3)
            max_theoretical_investment = base_size * ((self.martingale_multiplier ** (self.martingale_max_levels + 1) - 1) / (self.martingale_multiplier - 1))
            investment_limit = max_theoretical_investment * 0.9  # 90%安全边际

            if total_invested >= investment_limit:
                logger.warning(f"{symbol}: 总投入{total_invested:.2f}U已接近上限{investment_limit:.2f}U，停止马丁")
                return False

            logger.info(f"{symbol}: 总投入{total_invested:.2f}U < 限制{investment_limit:.2f}U ✓")

            # 所有条件满足
            logger.info(f"✅ {symbol}: 马丁加仓条件全部满足 - "
                       f"保证金浮亏{margin_loss_pct:.2%}, 价格{current_price:.6f}, 层级{current_level}")
            return True

        except Exception as e:
            logger.error(f"{symbol}: 检查马丁触发条件失败: {e}")
            return False

    def can_add_martingale_level(self, symbol: str) -> bool:
        """检查是否可以加仓"""
        try:
            position = self.active_positions.get(symbol)
            if not position:
                return False

            # 检查是否是马丁持仓
            if not position.get('is_martingale', False):
                logger.info(f"{symbol}: 非马丁持仓，无法加仓")
                return False

            # 检查当前层级
            current_level = position.get('martingale_level', 0)
            max_level = self.martingale_max_levels + 1  # +1 因为包含初始层级

            if current_level >= max_level:
                logger.info(f"{symbol}: 已达到最大马丁层数 {max_level}")
                return False

            return True

        except Exception as e:
            logger.error(f"检查马丁加仓条件失败: {symbol} - {e}")
            return False

    def get_next_martingale_size(self, symbol: str) -> float:
        """计算下次马丁加仓数量"""
        try:
            position = self.active_positions.get(symbol)
            if not position:
                return 0.0

            base_size = position.get('base_position_size', self.position_size_usdt)
            current_level = position.get('martingale_level', 1)

            # 计算下一层级的仓位大小：base_size * multiplier^level
            next_level = current_level + 1
            next_size_usdt = base_size * (self.martingale_multiplier ** (next_level - 1))

            logger.debug(f"{symbol}: 计算马丁仓位 - 当前层级:{current_level}, 下层级:{next_level}, 下次仓位:{next_size_usdt}U")
            return self._safe_float(next_size_usdt)

        except Exception as e:
            logger.error(f"计算马丁仓位失败: {symbol} - {e}")
            return 0.0

    async def add_martingale_position(self, symbol: str, signal: Dict) -> bool:
        """马丁加仓"""
        try:
            position = self.active_positions.get(symbol)
            if not position:
                logger.error(f"马丁加仓失败: {symbol} 没有活跃持仓")
                return False

            # 获取当前市场价格
            ticker = await self.exchange.fetch_ticker(symbol)
            current_price = self._safe_float(ticker.get('last', 0))
            signal_price = self._safe_float(signal.get('price', 0))

            # 价格安全检查
            if current_price <= 0:
                logger.error(f"马丁加仓失败: {symbol} 获取到无效价格")
                return False

            price_diff_pct = abs(signal_price - current_price) / current_price * 100
            if price_diff_pct > 0.5:
                logger.warning(f"{symbol}: 马丁加仓价格偏差过大 {price_diff_pct:.2f}%，使用市场价格")

            # 使用市场价格
            price = current_price

            # 计算加仓数量
            next_size_usdt = self.get_next_martingale_size(symbol)
            if next_size_usdt <= 0:
                logger.error(f"马丁加仓失败: {symbol} 计算仓位大小失败")
                return False

            quantity = self._safe_float(next_size_usdt / price)
            if quantity <= 0:
                logger.error(f"马丁加仓失败: {symbol} 计算数量失败")
                return False

            logger.info(f"🔄 执行马丁加仓: {symbol}, 价格: {price:.6f}, 数量: {quantity:.6f}, 金额: {next_size_usdt:.2f}U")

            # 优先使用限价单加仓，失败则回退市价单（多空对称）
            order = None
            order_success = False

            if self.use_limit_orders:
                try:
                    side_short = str(position.get('side', 'long')).lower() == 'short'
                    if side_short:
                        limit_price = price * (1 + self.price_offset_pct)
                        logger.info(f"尝试挂单马丁加仓(做空): {symbol}, 挂单价: {limit_price:.6f}")
                        order = await self.exchange.create_limit_sell_order(
                            symbol=symbol,
                            amount=quantity,
                            price=limit_price,
                            params={'type': 'future'}
                        )
                    else:
                        limit_price = price * (1 - self.price_offset_pct)
                        logger.info(f"尝试挂单马丁加仓(做多): {symbol}, 挂单价: {limit_price:.6f}")
                        order = await self.exchange.create_limit_buy_order(
                            symbol=symbol,
                            amount=quantity,
                            price=limit_price,
                            params={'type': 'future'}
                        )

                    # 等待挂单成交（最多等30秒）
                    for _ in range(6):
                        await asyncio.sleep(5)
                        order_status = await self.exchange.fetch_order(order['id'], symbol)
                        if order_status['status'] == 'closed':
                            order = order_status
                            order_success = True
                            logger.info("✓ 马丁挂单成交")
                            break
                        elif order_status['status'] == 'canceled':
                            logger.warning("⚠️ 马丁挂单被取消")
                            break

                    # 超时未成交则取消
                    if not order_success and order and order.get('status') == 'open':
                        logger.warning("⚠️ 马丁挂单超时未成交，取消后改用市价单")
                        try:
                            await self.exchange.cancel_order(order['id'], symbol)
                        except Exception as cancel_error:
                            logger.warning(f"取消马丁挂单失败: {cancel_error}")
                except Exception as limit_error:
                    logger.warning(f"马丁限价加仓失败，改用市价单: {limit_error}")

            if not order_success:
                if str(position.get('side', 'long')).lower() == 'short':
                    order = await self.exchange.create_market_sell_order(
                        symbol=symbol,
                        amount=quantity,
                        params={'type': 'future'}
                    )
                else:
                    order = await self.exchange.create_market_buy_order(
                        symbol=symbol,
                        amount=quantity,
                        params={'type': 'future'}
                    )

            if order['status'] == 'closed':
                # 更新持仓信息
                actual_price = self._safe_float(order.get('average', price), price)
                actual_quantity = self._safe_float(order.get('filled', quantity), quantity)
                actual_value = self._safe_float(actual_quantity * actual_price)

                # 更新马丁持仓（新增last_martingale_time）
                await self.update_martingale_position(symbol, {
                    'level': position['martingale_level'] + 1,
                    'size': actual_quantity,
                    'price': actual_price,
                    'time': datetime.now().isoformat(),
                    'order_id': str(order.get('id', '')),
                    'invested_usdt': actual_value
                })

                logger.info(f"✅ 马丁加仓成功: {symbol}, 层级: {position['martingale_level'] + 1}, "
                          f"加仓价格: {actual_price:.6f}, 加仓数量: {actual_quantity:.6f}")

                # 发送马丁加仓通知
                if hasattr(self, 'dingtalk') and self.dingtalk:
                    self.dingtalk.send_trading_notification("martingale_add", symbol, {
                        'level': position['martingale_level'] + 1,
                        'add_price': actual_price,
                        'add_size': actual_quantity,
                        'total_invested': position.get('total_invested_usdt', 0) + actual_value
                    })

                return True
            else:
                logger.error(f"马丁加仓订单失败: {symbol}, 订单状态: {order.get('status')}")
                return False

        except Exception as e:
            logger.error(f"马丁加仓异常: {symbol} - {e}")
            return False

    async def update_martingale_position(self, symbol: str, new_trade: Dict):
        """更新马丁持仓信息"""
        try:
            position = self.active_positions.get(symbol)
            if not position:
                logger.error(f"更新马丁持仓失败: {symbol} 没有活跃持仓")
                return

            # 添加新的交易记录
            history = position.get('martingale_history', [])
            history.append(new_trade)

            # 计算新的总量和平均成本
            total_size = sum(self._safe_float(trade.get('size', 0)) for trade in history)
            total_cost = sum(self._safe_float(trade.get('size', 0)) * self._safe_float(trade.get('price', 0)) for trade in history)
            average_price = self._safe_float(total_cost / total_size) if total_size > 0 else 0
            total_invested = sum(self._safe_float(trade.get('invested_usdt', 0)) for trade in history)

            # 更新持仓信息（添加last_martingale_time）
            position.update({
                'martingale_level': new_trade['level'],
                'martingale_history': history,
                'size': total_size,
                'entry_price': average_price,
                'total_invested_usdt': total_invested,
                'order_id': new_trade['order_id'],  # 更新为最新订单ID
                'last_martingale_time': datetime.now()  # 记录最后一次马丁时间
            })

            # 重新计算止损止盈 - 基于新的平均成本（区分多空）
            side = str(position.get('side', 'long')).lower()
            if side == 'short':
                new_stop_loss = self._safe_float(average_price * (1 + self.stop_loss_pct))
                new_take_profit = self._safe_float(average_price * (1 - self.take_profit_pct))
            else:
                new_stop_loss = self._safe_float(average_price * (1 - self.stop_loss_pct))
                new_take_profit = self._safe_float(average_price * (1 + self.take_profit_pct))

            position.update({
                'stop_loss_price': new_stop_loss,
                'take_profit_price': new_take_profit
            })

            logger.info(f"📊 {symbol} 马丁持仓更新: 层级{new_trade['level']}, 总量{total_size:.6f}, 平均成本{average_price:.6f}, 新止损{new_stop_loss:.6f}, 新止盈{new_take_profit:.6f}")

            # 保存到Redis
            await self.save_positions()

        except Exception as e:
            logger.error(f"更新马丁持仓失败: {symbol} - {e}")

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
        # 停止风险管理任务
        if self.risk_management_task and not self.risk_management_task.done():
            try:
                self.trading_enabled = False  # 信号任务停止
                self.risk_management_task.cancel()
                await asyncio.wait_for(self.risk_management_task, timeout=5.0)
                logger.info("风险管理任务已停止")
            except asyncio.TimeoutError:
                logger.warning("风险管理任务停止超时")
            except Exception as e:
                logger.error(f"停止风险管理任务失败: {e}")

        if self.exchange:
            try:
                if hasattr(self.exchange, 'close'):
                    await self.exchange.close()
                    logger.info("交易所连接已关闭")
                else:
                    logger.info("交易所连接无需手动关闭")
            except Exception as e:
                logger.error(f"关闭交易所连接失败: {e}")

        # 关闭Redis连接
        if hasattr(self, 'redis_client') and self.redis_client:
            try:
                await self.redis_client.close()
                logger.info("Redis连接已关闭")
            except Exception as e:
                logger.error(f"关闭Redis连接失败: {e}")
