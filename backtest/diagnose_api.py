"""
Binance API 连接诊断工具
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import time
import hmac
import hashlib
from urllib.parse import urlencode
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_api_keys():
    """加载API密钥"""
    try:
        # 尝试从 core.config 导入
        from core.config import BN_API_KEY, BN_API_SECRET
        return BN_API_KEY, BN_API_SECRET
    except ImportError:
        try:
            # 兼容旧的配置文件位置
            from config.config import BINANCE_API_KEY, BINANCE_API_SECRET
            return BINANCE_API_KEY, BINANCE_API_SECRET
        except ImportError:
            logger.error("无法导入配置文件，请确认core/config.py存在")
            return None, None


def generate_signature(query_string, secret):
    """生成签名"""
    return hmac.new(
        secret.encode('utf-8'),
        query_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()


def test_connection(base_url, name):
    """测试连接"""
    logger.info(f"\n{'='*60}")
    logger.info(f"测试 {name} 连接")
    logger.info(f"{'='*60}")

    try:
        # 测试公开端点（不需要API Key）
        response = requests.get(f"{base_url}/fapi/v1/ping", timeout=5)

        if response.status_code == 200:
            logger.info(f"✓ {name} 可访问")
            return True
        else:
            logger.error(f"✗ {name} 返回状态码: {response.status_code}")
            return False

    except requests.exceptions.RequestException as e:
        logger.error(f"✗ {name} 连接失败: {e}")
        return False


def test_server_time(base_url, name):
    """测试服务器时间"""
    logger.info(f"\n--- 测试 {name} 服务器时间 ---")

    try:
        response = requests.get(f"{base_url}/fapi/v1/time", timeout=5)

        if response.status_code == 200:
            server_time = response.json()['serverTime']
            local_time = int(time.time() * 1000)
            diff = abs(server_time - local_time)

            logger.info(f"✓ 服务器时间: {server_time}")
            logger.info(f"  本地时间: {local_time}")
            logger.info(f"  时间差: {diff}ms")

            if diff > 5000:
                logger.warning(f"⚠ 时间差过大（{diff}ms），可能导致签名失败")
                logger.warning("  建议同步系统时间")
            else:
                logger.info(f"✓ 时间同步正常")

            return True
        else:
            logger.error(f"✗ 获取服务器时间失败: {response.status_code}")
            return False

    except Exception as e:
        logger.error(f"✗ 测试服务器时间失败: {e}")
        return False


def test_api_key_permissions(base_url, api_key, api_secret, name):
    """测试API Key权限"""
    logger.info(f"\n--- 测试 {name} API Key权限 ---")

    if not api_key or not api_secret:
        logger.error("✗ API Key或Secret未配置")
        return False

    logger.info(f"API Key: {api_key[:8]}...{api_key[-4:]}")

    # 测试API Key有效性（使用账户信息端点）
    timestamp = int(time.time() * 1000)
    params = {
        'timestamp': timestamp,
        'recvWindow': 10000
    }

    query_string = urlencode(params)
    signature = generate_signature(query_string, api_secret)
    params['signature'] = signature

    headers = {
        'X-MBX-APIKEY': api_key
    }

    try:
        response = requests.get(
            f"{base_url}/fapi/v2/account",
            params=params,
            headers=headers,
            timeout=10
        )

        logger.info(f"请求URL: {response.url}")
        logger.info(f"响应状态码: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            logger.info(f"✓ API Key有效，可以访问合约账户")
            logger.info(f"  账户余额: {data.get('totalWalletBalance', 'N/A')} USDT")
            logger.info(f"  可用余额: {data.get('availableBalance', 'N/A')} USDT")
            return True

        elif response.status_code == 404:
            logger.error(f"✗ 404 Not Found - API Key未启用合约权限")
            logger.error(f"")
            logger.error(f"解决方法：")
            logger.error(f"1. 登录 Binance → API管理")
            logger.error(f"2. 编辑你的API Key")
            logger.error(f"3. 勾选 'Enable Futures' 或 'Enable USD-M Futures'")
            logger.error(f"4. 或者创建新的API Key并启用期货权限")
            return False

        elif response.status_code == 403:
            logger.error(f"✗ 403 Forbidden - IP限制")
            logger.error(f"")
            logger.error(f"解决方法：")
            logger.error(f"1. 检查API Key的IP白名单设置")
            logger.error(f"2. 添加你的当前IP到白名单")
            logger.error(f"3. 或暂时使用'不限制IP'（测试环境）")
            return False

        elif response.status_code == 401:
            logger.error(f"✗ 401 Unauthorized - API Key或签名错误")
            try:
                error_msg = response.json()
                logger.error(f"  错误信息: {error_msg}")
            except:
                logger.error(f"  响应内容: {response.text[:200]}")
            return False

        else:
            logger.error(f"✗ 未知错误: {response.status_code}")
            try:
                error_msg = response.json()
                logger.error(f"  错误信息: {error_msg}")
            except:
                logger.error(f"  响应内容: {response.text[:200]}")
            return False

    except Exception as e:
        logger.error(f"✗ 请求失败: {e}")
        return False


def test_exchange_info(base_url, name):
    """测试交易对信息"""
    logger.info(f"\n--- 测试 {name} 交易对信息 ---")

    try:
        response = requests.get(f"{base_url}/fapi/v1/exchangeInfo", timeout=10)

        if response.status_code == 200:
            data = response.json()
            symbols = [s['symbol'] for s in data['symbols'] if s['status'] == 'TRADING']
            logger.info(f"✓ 获取交易对信息成功")
            logger.info(f"  可交易对数量: {len(symbols)}")
            logger.info(f"  示例: {', '.join(symbols[:5])}")
            return True
        else:
            logger.error(f"✗ 获取交易对信息失败: {response.status_code}")
            return False

    except Exception as e:
        logger.error(f"✗ 测试失败: {e}")
        return False


def get_current_ip():
    """获取当前公网IP"""
    logger.info(f"\n--- 获取当前IP ---")

    try:
        response = requests.get('https://api.ipify.org?format=json', timeout=5)
        if response.status_code == 200:
            ip = response.json()['ip']
            logger.info(f"✓ 当前公网IP: {ip}")
            logger.info(f"  请确认此IP在Binance API白名单中")
            return ip
        else:
            logger.warning(f"⚠ 无法获取IP")
            return None
    except Exception as e:
        logger.warning(f"⚠ 获取IP失败: {e}")
        return None


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("Binance API 诊断工具")
    logger.info("=" * 60)

    # 加载API密钥
    api_key, api_secret = load_api_keys()

    # 获取当前IP
    get_current_ip()

    # 测试Binance主站（国际版）
    binance_base = "https://fapi.binance.com"
    binance_ok = test_connection(binance_base, "Binance国际版")

    if binance_ok:
        test_server_time(binance_base, "Binance国际版")
        test_exchange_info(binance_base, "Binance国际版")

        if api_key and api_secret:
            test_api_key_permissions(binance_base, api_key, api_secret, "Binance国际版")
        else:
            logger.warning("⚠ 未配置API Key，跳过权限测试")

    # 总结
    logger.info("\n" + "=" * 60)
    logger.info("诊断完成")
    logger.info("=" * 60)

    if not binance_ok:
        logger.error("\n可能的问题：")
        logger.error("1. 网络连接问题（防火墙/代理）")
        logger.error("2. Binance服务不可用")
        logger.error("3. 需要使用VPN访问")

    logger.info("\n如果仍然无法解决，请检查：")
    logger.info("1. Binance账户是否开通了合约交易")
    logger.info("2. API Key是否勾选了 'Enable Futures'")
    logger.info("3. IP白名单设置是否正确")
    logger.info("4. 系统时间是否同步")


if __name__ == "__main__":
    main()
