import asyncio
import json
from collections import defaultdict
from websocket import WebSocketApp
import aiohttp
import os
import time
import redis
import pandas as pd
import numpy as np
import aioredis
from config import *
import logging
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)

logger = logging.getLogger(__name__)
os.environ["http_proxy"] = HTTP_PROXY
os.environ["https_proxy"] = HTTPS_PROXY

SYMBOL = "btcusdt"
orderbook = None

BINANCE_WS_API = "wss://stream.binance.com:9443/ws"
BINANCE_REST_API = "https://api.binance.com/api/v3/depth"

async def fetch_depth_snapshot(symbol, limit=1000):
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{BINANCE_REST_API}?symbol={symbol.upper()}&limit={limit}", proxy=HTTP_PROXY) as response:
            snapshot = await response.json()
            return {
                "bids": {float(price): float(quantity) for price, quantity in snapshot["bids"]},
                "asks": {float(price): float(quantity) for price, quantity in snapshot["asks"]},
                "lastUpdateId": snapshot["lastUpdateId"],
                "current_price": float(snapshot["asks"][-1][0])
            }

def update_orderbook_side(redis, orderbook_side, symbol, updates):
    for price, quantity in updates:
        price = float(price)
        quantity = float(quantity)
        if quantity == 0:
            if price in orderbook_side:
                del orderbook_side[price]
                #r = redis.zremrangebyscore(symbol, min=price, max=price)
                #print(symbol, "delete price", price, "count:", r)
        else:
            orderbook_side[price] = quantity
    return orderbook_side

def process_orderbook_event(redis, orderbook, event):
    lastUpdateId = orderbook["lastUpdateId"]

    if event["u"] <= lastUpdateId:
        return
    if event["U"] <= lastUpdateId + 1 and event["u"] >= lastUpdateId + 1:
        # print("bids update:", event["b"][0], "asks update", event["b"][0])
        order_bids = update_orderbook_side(redis, orderbook["bids"], f'orderbook:{event["s"]}:bids', event["b"])
        order_asks = update_orderbook_side(redis, orderbook["asks"], f'orderbook:{event["s"]}:asks', event["a"])
        orderbook["asks"] = order_asks
        orderbook["bids"] = order_bids
        orderbook["lastUpdateId"] = event["u"]
    else:
        raise ValueError("Missed an event, please reinitialize the orderbook.")
    return orderbook
    
    
async def clean_by_size(redis, key, max_depth=1000):
    # Remove the lowest (for bids) or highest (for asks) price if the size exceeds max_depth
    size = await redis.zcard(key)
    if size > max_depth:
        if 'bids' in key:
            await redis.zpopmin(key)
        elif 'asks' in key:
            await redis.zpopmax(key)

def clean_by_bound(redis, key, current_price, threshold=0.2):
    # 维护一个 20%的bid和ask列表
    """
    lower_bound = current_price * 0.975
    llower_bound = current_price * 0.99
    upper_bound = current_price * 1.025
    uupper_bound = current_price * 1.01
    if "bids" in key:
        await redis.zremrangebyscore(key, '-inf', f'({lower_bound}')
        await redis.zremrangebyscore(key, f'({llower_bound}', '+inf')
        #logging.info(f"【bids clean log】current price:{current_price}, delete[-inf, {lower_bound}], delete[{llower_bound}, +inf]")
    elif 'asks' in key:
        await redis.zremrangebyscore(key, f'({upper_bound}', '+inf')
        await redis.zremrangebyscore(key, '-inf', f'({uupper_bound}')
        #logging.info(f"【asks clean log】current price:{current_price}, delete[{upper_bound}, +inf], delete[-inf, {uupper_bound}]")
    """
    lower_bound = current_price * (1 - threshold)
    upper_bound = current_price * (1+ threshold)
    if "bids" in key:
        redis.zremrangebyscore(key, '-inf', f'({lower_bound}')
    elif 'asks' in key:
        redis.zremrangebyscore(key, f'({upper_bound}', '+inf')
    


    
def store_orderbook_side(redis, key, side_data, current_price):

    for price, amount in side_data.items():
        data = json.dumps({'price': price, 'amount': amount, 'timestamp': time.time()})
        # 清除存在价格的缓存在进行更新
        redis.zremrangebyscore(key, min=float(price), max=float(price))
        #加入新数据
        redis.zadd(key, {data: float(price)})
        # Check the size of the Sorted Set
        # await clean_by_size(redis, key, max_depth=1000)
    clean_by_bound(redis, key, current_price)
        
    

async def subscribe_orderbook(symbol, orderbook, aredis, redis):
    async with aiohttp.ClientSession() as session:
            retries = 0
            max_retries = 5
            while retries <= max_retries:
                try:
                    async with session.ws_connect(f"{BINANCE_WS_API}/{symbol}@depth@1000ms", proxy=HTTP_PROXY) as ws:

                        async for msg in ws:
                            event = json.loads(msg.data)
                            orderbook = process_orderbook_event(redis, orderbook, event)
                            store_orderbook_side(redis, f'orderbook:{symbol}:bids', orderbook['bids'], orderbook["current_price"])
                            store_orderbook_side(redis, f'orderbook:{symbol}:asks', orderbook['asks'], orderbook["current_price"])
                except Exception as e:
                    logging.error(f"fetch liquidation data error, {str(e)}")
                    orderbook = await fetch_depth_snapshot(symbol)
                    store_orderbook_side(redis, f'orderbook:{symbol}:bids', orderbook['bids'], orderbook["current_price"])
                    store_orderbook_side(redis, f'orderbook:{symbol}:asks', orderbook['asks'], orderbook["current_price"])
                    retries += 1
                    


def standardize(data_list, data):
    mean = np.mean(data_list)
    std_dev = np.std(data_list)
    return (data - mean) / std_dev

def alert_level(z_score):
    z1 = 1.5
    z2 = 2.5
    z3 = 3.5
    if z_score < z1:
        return "!"
    elif z_score >= z1 and z_score < z2:
        return "!!"
    elif z_score >= z2 and z_score < z3:
        return "!!!"
    elif z_score > z3:
        return "!!!!"
    

def alert_order_pct(redis, symbol, low, high):
 
    bids = redis.zrevrangebyscore(f"orderbook:{symbol}:bids", min='-inf', max='+inf')
    bids = [eval(bid.decode("utf-8")) for bid in bids]
    asks = redis.zrevrangebyscore(f"orderbook:{symbol}:asks", min='-inf', max='+inf')
    asks = [eval(ask.decode("utf-8")) for ask in asks]
    df_bids = pd.DataFrame(bids)
    df_asks = pd.DataFrame(asks)
    pressure = 0.0
    bids = 0.0
    asks = 0.0
    if not df_bids.empty and not df_asks.empty:
        df_bids = df_bids.loc[(df_bids["price"] >= df_bids["price"].max() * (1-high)) & (df_bids["price"] <= df_bids["price"].max() * (1-low))]
        df_asks = df_asks.loc[(df_asks["price"] <= df_asks["price"].min() * (1+high)) & (df_asks["price"] >= df_asks["price"].min() * (1+low))]
        #print("bids range", df_bids["price"].min(), df_bids["price"].max())
        #print("asks range", df_asks["price"].min(), df_asks["price"].max())
        
        if not df_bids.empty and not df_asks.empty:
            bids = sum(df_bids["amount"].to_list())
            asks = sum(df_asks["amount"].to_list())
            pressure = (bids - asks) / (bids + asks)
            #print("bids:", bids, "asks", asks)
    return pressure, asks, bids


async def monitor_order_depth(redis, symbol, low=0.01, high=0.025):
    time.sleep(5)
    print("开始执行orderbook 监控")
    alert_window = [0.0]*10
    level = "-"
    while True:
        try:
            low, high = 0.01, 0.025
            pressure_1_25, asks, bids = alert_order_pct(redis, symbol, low, high)
            data = json.dumps({"order_depth": pressure_1_25, "asks": asks, "bids": bids})
            redis.zadd(f"order_depth:{symbol}", {data: int(time.time())})
            logging.info(f"asks: {asks}, bids: {bids}, pressure:{pressure_1_25:.2f}")
        except Exception as e:
            logger.error(f"Error calc orderbook depth for {symbol}: {e}", str(e))
        await asyncio.sleep(60)

async def update_snapshot(redis, symbol):
    while True:
        orderbook = await fetch_depth_snapshot(symbol)
        store_orderbook_side(redis, f'orderbook:{symbol}:bids', orderbook['bids'], orderbook["current_price"])
        store_orderbook_side(redis, f'orderbook:{symbol}:asks', orderbook['asks'], orderbook["current_price"])
        await asyncio.sleep(120)

async def fetch_orderbook(aredis, redis, symbol):
    print("开始执行orderbook init")
    orderbook = await fetch_depth_snapshot(symbol)
    await subscribe_orderbook(symbol, orderbook, aredis, redis)

async def init_order_book(redis, symbol):
    await redis.delete(f'orderbook:{symbol}:bids')
    await redis.delete(f'orderbook:{symbol}:asks')
    await redis.delete(f'order_depth:{symbol}')
    await asyncio.sleep(5)
    print("清空orderbook")


async def main():
    aredis = await aioredis.from_url('redis://localhost:6379/3')
    redis_client = redis.Redis(host="127.0.0.1", port=6379, db=3)
    tasks = []
    symbol = SYMBOL
    await init_order_book(aredis, symbol)
    tasks.append(asyncio.create_task(fetch_orderbook(aredis, redis_client, symbol)))
    tasks.append(asyncio.create_task(monitor_order_depth(redis_client, symbol)))
    tasks.append(asyncio.create_task(update_snapshot(redis_client, symbol)))
    await asyncio.gather(*tasks)

  
if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(main())
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()