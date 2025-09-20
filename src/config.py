HTTP_PROXY = "http://localhost:7890"
HTTPS_PROXY = "http://localhost:7890"

BN_API_KEY = "NSKvDYxR6SP4YDHi4ltFsSKY1sYq0L0SdTtY2lyKAnaVRoPe2fSs8uqcDeDpc60p"
BN_API_SECRET = "DfG51bUCPAOXM1c6stXGvoLr38cvEmgpmyZfPMbTL7TaVqSWFnB9ozyZURDXYA4x"
BN_LISTEN_KEY = "oWuKMlK1QxDhMMbS87HaezTaBU9nJQwAYpuF1PH8cocbOZ3I0rm5MsKaqWHpO9rt"



appid = "1148928518948929566"
publickey = "c07cb7ba0498cb3aabe048db2f2c3d8c25a89a1c1a74d3baf1bb7be1d34c87d8"
token = "MTE0ODgwMDk5NDQwMzE2MDE0NA.GWoXf8.yWb7X9lh61BB0Y5ATp-r4ArUL3m32QsnEYAn7g"
url = "https://discord.com/api/oauth2/authorize?client_id=1148800994403160144&permissions=8&scope=bot"
webhook_url = "https://discord.com/api/webhooks/1150697175609786418/0ra8yty3RU2HD5HN33HBZShO8MIL_KNFh2zn7VPPX4eUWo3AVgipq8j6yFCnXMwUpGG0"

io_webhook_url = "https://discordapp.com/api/webhooks/1150812458055901316/Kip1NXBUvkx932gBba2U5g4UMgixRCVNHzkRYiLGTiTHnIy94V2Q99UIVBXEuWEngIv-"
lq_webhook_url = "https://discord.com/api/webhooks/1150697175609786418/0ra8yty3RU2HD5HN33HBZShO8MIL_KNFh2zn7VPPX4eUWo3AVgipq8j6yFCnXMwUpGG0"

# Define the WebSocket URLs for the liquidation, ticker and depth data
liquidation_url = "wss://fstream.binance.com/ws/!forceOrder@arr"
ticker_url = "wss://stream.binance.com:9443/ws/!ticker@arr"
depth_url = "wss://stream.binance.com:9443/ws/{symbol}@depth@1000ms"
depth_snapshot_url = "https://api.binance.com/api/v3/depth?symbol={symbol}&limit={limit}"


ticker_db = 'redis://localhost:6388/4'
liq_db = 'redis://localhost:6388/1'
ob_db = 'redis://localhost:6388/3'
oi_db = 'redis://localhost:6388/0'
signal_db = 'redis://localhost:6388/2'

"""
ticker_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@130.162.146.89:6379/4'
liq_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@130.162.146.89:6379/1'
ob_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@130.162.146.89:6379/3'
oi_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@130.162.146.89:6379/0'
signal_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@130.162.146.89:6379/2'


ticker_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@alibgp02.201lab.top:16379/4'
liq_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@alibgp02.201lab.top:16379/1'
ob_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@alibgp02.201lab.top:16379/3'
oi_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@alibgp02.201lab.top:16379/0'
signal_db = 'redis://:RNZ6E9j3kV8pCq1mH4t2W7xB@alibgp02.201lab.top:16379/2'
"""
DEFAULT_SYMBOLS = [
    "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", 
    "ADA/USDT", "SOL/USDT", "DOGE/USDT", "DOT/USDT", 
    "UNI/USDT", "LINK/USDT", "AVAX/USDT", "MEME/USDT", 
    "PUMP/USDT", "PEOPLE/USDT", "BOME/USDT", "ARB/USDT", 
    "FTM/USDT", "AXS/USDT", "SAND/USDT", "ENA/USDT",
    "NEAR/USDT", "ALGO/USDT", "XLM/USDT", "AAVE/USDT",
    "XPL/USDT", "FIL/USDT", "ARB/USDT", "ETHFI/USDT",
    "LINEA/USDT", "IP/USDT", "FARTCOIN/USDT",
    "LIT/USDT", "MKR/USDT", 
    "SUSHI/USDT", "CRV/USDT", "1000BONK/USDT", 
    "1000SHIB/USDT", "1000PEPE/USDT", "AVAX/USDT", 
    "PENGU/USDT", "AAVE/USDT","HYPER/USDT", 
    "SUI/USDT", "TRX/USDT", "TRUMP/USDT", "PUMP/USDT", "WIF/USDT", 
    "HBAR/USDT", "APT/USDT", "SEI/USDT", "LDO/USDT", "TAO/USDT", 
    "TON/USDT", "TIA/USDT", "INJ/USDT", "HBAR/USDT",  
    "ONDO/USDT", "FET/USDT", "NMR/USDT", "ETC/USDT", "BCH/USDT"]