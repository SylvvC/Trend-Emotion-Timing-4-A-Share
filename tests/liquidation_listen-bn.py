import os
import time
import datetime
import logging
import traceback
from collections import defaultdict

import json
import aiohttp
import redis
import aioredis
import websockets
import pandas as pd
import numpy as np
import asyncio
import ccxt.async_support as ccxt
import discord
from discord.ext import commands
from discord import Webhook

from common import *
from config import *


logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)

logger = logging.getLogger(__name__)



os.environ["http_proxy"] = HTTP_PROXY
os.environ["https_proxy"] = HTTPS_PROXY
proxies = {'http': HTTP_PROXY, 'https': HTTPS_PROXY}

async def create_exchange():
    session = aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False))
    exchange = ccxt.binance({
        'apiKey': BN_API_KEY,
        'secret': BN_API_SECRET,
        'aiohttp_proxy': HTTP_PROXY,
        'aiohttpClient': session,
        'rateLimit': 1200,
        'enableRateLimit': True,
        'options': {
            'defaultType': 'future',
            'adjustForTimeDifference ':True
        },
    })
    return session, exchange

def get_symbols(redis_client):
    keys = redis_client.keys("liquidation:*")
    symbols = [key.decode("utf-8").split("liquidation:")[1] for key in keys]
    return symbols

def alert_level(z_score):
    z1 = 1.5
    z2 = 2.5
    z3 = 3.5
    if z_score < z1:
        return "💥"
    elif z_score >= z1 and z_score < z2:
        return "💥💥"
    elif z_score >= z2 and z_score < z3:
        return "💥💥💥"
    elif z_score > z3:
        return "👺👺💥💥💥💥"
    
def get_direction(direction):
    return "多头爆仓" if direction == "SELL" else "空头爆仓"


def standardize(df, liq):
    df["q"] = df["q"].astype("float64")
    df["ap"] = df["ap"].astype("float64")
    p = df["q"] * df["ap"]
    mean = np.mean(p.to_numpy())
    std_dev = np.std(p)
    
    # Prevent division by zero
    if std_dev == 0:
        return 0
    return (liq - mean) / std_dev

def to_iso(timestamp):
    return datetime.datetime.utcfromtimestamp(timestamp).strftime('%Y-%m-%dT%H:%M:%SZ')

async def send_liq_alert_msg(msg):
    async with aiohttp.ClientSession() as session:
        webhook = Webhook.from_url(lq_webhook_url, proxy=HTTP_PROXY, session=session)
        await webhook.send(embed=msg)

def detect_anomalies(df, window_size, overlap_ratio):
    step_size = int(window_size * (1 - overlap_ratio))
    anomalies = []
    now = datetime.datetime.now()

    for i in range(0, len(df)-1, step_size):
        window = df.iloc[i:i + window_size]
        cumulative_liq = window['m'].sum()

        start_time = window['datetime'].min()
        end_time = window['datetime'].max()
        #print(start_time, end_time)
        anomalies.append((start_time, end_time, cumulative_liq))
    #print(anomalies)
    return anomalies

def get_tgt_pct_change(df, timeframe="4H", datetime="datetime", value="openInterestAmount", latest=True):
    df["T"] = pd.to_datetime(df["datetime"])
    df = df.set_index("T")
    df_count = df["openInterestAmount"].resample(timeframe, label="right").last()
    print(df_count)
    change = df_count.pct_change()
    return change.iloc[-1]

async def handle_liquidation_data(max_retries=5, retry_delay=5):
    redis = await aioredis.from_url(liq_db)
    signal_redis = await aioredis.from_url(signal_db)
    async with aiohttp.ClientSession().ws_connect(liquidation_url, proxy=HTTP_PROXY) as websocket:
        logger.info("Liquidation WebSocket connection opened.")
        retries = 0
        max_retries = 5
        while retries <= max_retries:
            try:
                async for message in websocket:
                    data = json.loads(message.data)
                    s = data["o"]["s"]
                    money = f"{float(data['o']['q'])*float(data['o']['ap']):.2f}$"
                    
                    # add liq
                    if data.get("E", None):
                        redis_key = "liquidation:"+s
                        await redis.zadd(redis_key, {str(data): data["E"]})

                    # get liq
                    zset_key = f"liquidation:{s}"
                    data_list = []
                    zset_data = await redis.zrange(zset_key, 0, -1, withscores=True)
                    for item, timestamp in zset_data:
                        item_dict = eval(item.decode("utf-8"))
                        item_dict["timestamp"] = timestamp
                        data_list.append(item_dict["o"])
                    df_liq = pd.DataFrame(data_list)
                    if df_liq.empty: continue

                    z_score = standardize(df_liq, float(data['o']['q'])*float(data['o']['ap']))
                    level = alert_level(z_score)
                    direction = get_direction(data["o"]["S"])
                    
                    # 取出该爆仓信息相关的所有信息
                    df_liq = df_liq.loc[df_liq["S"] == data["o"]["S"]]
                    df_liq["datetime"] = pd.to_datetime(df_liq["T"], unit='ms').dt.tz_localize('UTC').dt.tz_convert('Asia/Shanghai').dt.tz_localize(None).dt.floor("s")
                    df_liq = df_liq.set_index("datetime")
                    df_liq["q"] = df_liq["q"].astype("float64")
                    df_liq["ap"] = df_liq["ap"].astype("float64")
                    df_liq["m"] = df_liq["q"]*df_liq["ap"]
                    df_liq = df_liq["m"].resample('min').sum().reset_index()
                    anomalies = detect_anomalies(df_liq, 15, 0.3)
                    if anomalies:
                        start, end, money = anomalies[-1]
                    else:
                        continue

                    if money > 5000:
                        msg = f"{s}\t{level}\t{direction}\t{start}-{end}\t{money:.2f}"
                        logger.info(msg=msg)

                    # 信息模版
                    """
                    embed = discord.Embed(
                        title=f"Liquidation Alert",
                        color=discord.Colour.blurple(),
                    )
                    embed.add_field(name="COIN", value=s, inline=True)
                    embed.add_field(name="Level", value=level, inline=True)
                    embed.add_field(name="Direction", value=direction, inline=True)
                    embed.add_field(name="Money", value=f"{money:.2f}", inline=True)

         
                    if data["o"]["s"] == "ETHUSDT" or data["o"]["s"] == "BTCUSDT":
                        if (start <= datetime.datetime.now() - datetime.timedelta(minutes=2)  <= end) and money > 100000:
                            await send_liq_alert_msg(embed)
                    else:
                        if (start <= datetime.datetime.now()- datetime.timedelta(minutes=2) <= end) and money > 50000:
                            await send_liq_alert_msg(embed)
                    """  
            except websockets.ConnectionClosedError:
                print("Liquidation WebSocket connection closed.")
            except Exception as e:
                print(f"Liquidation WebSocket connection error: {traceback.print_exc(e)}")
            retries += 1
            await asyncio.sleep(retry_delay)


async def handle_ticker_data():
    redis = await aioredis.from_url(ticker_db)
    async with aiohttp.ClientSession().ws_connect(ticker_url, proxy=HTTP_PROXY) as websocket:
        logger.info("Ticker WebSocket connection opened.")
        try:
            async for message in websocket:
                    data_list = json.loads(message.data)
                    for data in data_list:
                        # add liq
                        if data.get("s", None):
                            redis_key = "ticker:"+data["s"]
                            await redis.hset(redis_key, mapping=data)
                        #logger.info(f"Ticker: {data['s']} | Price: {data['c']}")
        except websockets.ConnectionClosedError:
            logger.info("Ticker WebSocket connection closed.")
        except Exception as e:
            logger.info(f"Ticker WebSocket connection error: {e}")

        
async def fetch_oi_data(exchange, symbol, redis_client, limit=1000):

    while True:
        timeframe = "5m"
        #logger.info(symbol)
        today = datetime.date.today()
        tomorrow = today + datetime.timedelta(days=2)
        yesterday = today - datetime.timedelta(days=1)
        today_timestamp = int(time.mktime(time.strptime(str(yesterday), '%Y-%m-%d')))
        tomorrow_timestamp = int(time.mktime(time.strptime(str(tomorrow), '%Y-%m-%d'))) - 1
        before120 = datetime.datetime.now() - datetime.timedelta(minutes=120)

        try:
            #oi_data = await binance.fetch_open_interest(symbol+":USDT")
            redis_key = f"open_interest:{symbol}"

            open_interest = await exchange.fetch_open_interest_history(
                symbol=symbol,
                timeframe = timeframe, 
                since = exchange.parse8601(to_iso(before120.timestamp())), 
                limit = 100, 
                params = {"proxies": {
                    'http': HTTP_PROXY,
                    'https': HTTPS_PROXY,
                }}
            )

            for oi_data in open_interest:
                #print(f"{symbol}: {open_interest}")
                await redis_client.zadd(redis_key, {str(oi_data): oi_data["timestamp"]})
        except Exception as e:
            logger.error(f"Error fetching open interest for {symbol}: {e}", str(e))
        await asyncio.sleep(300)

# 计算变化率
def calculate_change_rate(old_value, new_value):
    return (new_value - old_value) / old_value

async def send_alert_by_webhook(msg, webhook_url):
    async with aiohttp.ClientSession() as session:
        webhook = Webhook.from_url(webhook_url, proxy=HTTP_PROXY, session=session)
        await webhook.send(embed=msg)

async def monitor_open_interest(exchange, redis_client, symbol, threshold):

    data = defaultdict(dict)
    timeframe = "5m"

    while True:

        redis_key = f"open_interest:{symbol}"

        latest_two_oi = await redis_client.zrevrange(redis_key, 0, 1, withscores=True)
        if len(latest_two_oi) < 2:
            logger.warn(f"Not enough data for {symbol}")
            return None

        latest, latest_time = eval(latest_two_oi[0][0].decode("utf-8")), latest_two_oi[0][1]
        prev, prev_time = eval(latest_two_oi[1][0].decode("utf-8")), latest_two_oi[1][1]
        
        open_interest = latest["openInterestValue"]
        if timeframe not in data:
            data[timeframe] = float(open_interest)
            continue

        old_open_interest = data[timeframe]
        
        change_rate = calculate_change_rate(old_open_interest, open_interest)
        message = f"{symbol} \t\t old_value: {old_open_interest} \t\t\t new_value: {open_interest} \t\t\t change_rate: {change_rate * 100:.2f}%"
        if abs(change_rate) >= threshold:
            logger.info(message)
            fr = await exchange.fetch_funding_rate(symbol=symbol)
            funding_rate = fr["fundingRate"]
            price = fr["markPrice"]
            turnover = float(latest["baseVolume"]) / float(open_interest)
            embed = discord.Embed(
                title=f"IO Change Alert",
                color=discord.Colour.blurple(),
            )
            embed.add_field(name="COIN", value=symbol.replace(":USDT", ""), inline=True)
            embed.add_field(name="5m IO CHG", value=f"{change_rate * 100:.2f}%", inline=True)
            embed.add_field(name="FR", value=f"{funding_rate * 100:.2f}%", inline=True)
            embed.add_field(name="Price", value=f"{price}", inline=True)
            embed.add_field(name="TurnOver", value=f"{turnover:.2f}", inline=True)
            
            await send_alert_by_webhook(msg=embed, webhook_url=io_webhook_url)

            #message = f"{symbol} in {timeframe} IO CHG :{change_rate * 100:.2f}% \t\t FR: {funding_rate * 100:.2f}%  \t\t Price: {price}\n"
            #await send_alert_to_channel(1148928518948929566, message)

        data[timeframe] = open_interest
        await asyncio.sleep(60)  # 每分钟检查一次


async def load_markets(exchange=None, reload=False):
    # 如果不执行reload就从redis获取
    if reload is False:
        redis_client = await aioredis.from_url(oi_db)
        keys = await redis_client.keys("open_interest:*")
        symbols = [key.decode("utf-8").split("open_interest:")[1] for key in keys]
    else:
        markets = exchange.load_markets()
        symbols = [symbol+":USDT" for symbol, market in markets.items() if symbol.endswith('/USDT')]
    return symbols


async def main():
    session, exchange = await create_exchange()

    # fetch_oi_tasks = [fetch_oi_data(exchange, symbol, redis) for symbol in await load_markets()]

    # monitor_oi_tasks = [monitor_open_interest(exchange, redis, symbol, 0.05) for symbol in await load_markets()]

    # handle_liquidation_data(),
    # handle_ticker_data()
    tasks = [
        handle_ticker_data()
    ]

    #tasks += fetch_oi_tasks

    #tasks += monitor_oi_tasks

    await asyncio.gather(*tasks)
    await exchange.close()
    await session.close()
    

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(main())
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()
