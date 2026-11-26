"""Hourly prices of US stocks on seven crypto venues, and official open/close. Public endpoints only."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from weekend.common import HOUR, get_json

RAW = "data/raw/weekend"
START = 1751328000000  # 2025-07-01
STOCKS = ["AAPL", "NVDA", "TSLA", "AMZN", "META", "GOOGL", "MSFT", "COIN", "HOOD", "MSTR", "CRCL", "INTC", "AMD", "MU",
          "SNDK", "PLTR", "NFLX", "ORCL", "AVGO", "TSM", "COST", "IREN", "NBIS", "CRWV", "RKLB", "MRVL", "DELL", "GME",
          "LLY", "MCD", "BABA", "ARM", "ASML", "APP", "QQQ", "SPY", "SPCX", "SMCI", "JPM", "WMT"]


def binance(s, now):
    out, t = {}, START
    while t < now:
        rows = get_json(f"https://fapi.binance.com/fapi/v1/klines?symbol={s}USDT&interval=1h&startTime={t}&limit=1500") or []
        out.update({int(k[0]): (float(k[4]), float(k[7])) for k in rows})
        if len(rows) < 1500:
            break
        t = int(rows[-1][0]) + HOUR
        time.sleep(.25)
    return out


def bybit(category, symbol, now):
    out, end = {}, now
    while end > START:
        x = get_json(f"https://api.bybit.com/v5/market/kline?category={category}&symbol={symbol}&interval=60&limit=1000&end={end}")
        rows = (x or {}).get("result", {}).get("list") or []
        out.update({int(k[0]): (float(k[4]), float(k[6])) for k in rows})
        if len(rows) < 1000:
            break
        end = int(rows[-1][0]) - 1
        time.sleep(.2)
    return out


def okx(s, now):
    out, after = {}, now + HOUR
    while after > START:
        x = get_json(f"https://www.okx.com/api/v5/market/history-candles?instId={s}-USDT-SWAP&bar=1H&limit=100&after={after}")
        rows = (x or {}).get("data") or []
        out.update({int(k[0]): (float(k[4]), float(k[7])) for k in rows})
        if len(rows) < 100:
            break
        after = int(rows[-1][0])
        time.sleep(.12)
    return out


def bitget(s, now):
    out, end = {}, now
    while end > START:
        x = get_json("https://api.bitget.com/api/v2/mix/market/history-candles?productType=usdt-futures"
                     f"&symbol={s}USDT&granularity=1H&limit=200&endTime={end}")
        rows = (x or {}).get("data") or []
        out.update({int(k[0]): (float(k[4]), float(k[6])) for k in rows})
        first = min((int(k[0]) for k in rows), default=end)
        if len(rows) < 100 or first >= end:
            break
        end = first
        time.sleep(.12)
    return out


def gate(s, now):
    out, t = {}, START // 1000
    while t * 1000 < now:
        end = min(t + 900 * 3600, now // 1000)
        rows = get_json(f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={s}X_USDT&interval=1h&from={t}&to={end}")
        out.update({int(k[0]) * 1000: (float(k[2]), float(k[1])) for k in rows or []})
        t = end + 3600
        time.sleep(.2)
    return out


def hyperliquid(s, now):
    """The last 5000 hours only: that is all the endpoint keeps."""
    body = {"type": "candleSnapshot", "req": {"coin": f"xyz:{s}", "interval": "1h", "startTime": now - 5000 * HOUR, "endTime": now}}
    rows = get_json("https://api.hyperliquid.xyz/info", body) or []
    time.sleep(4)
    return {k["t"]: (float(k["c"]), float(k["v"]) * float(k["c"])) for k in rows}


VENUES = {"binance": binance, "bybit-perp": lambda s, n: bybit("linear", s + "USDT", n),
          "bybit-token": lambda s, n: bybit("spot", s + "XUSDT", n), "okx": okx, "bitget": bitget,
          "gate-token": gate, "hyperliquid": hyperliquid}


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f)


def fetch_venue(venue, now):
    for s in STOCKS:
        path = f"{RAW}/venues/{venue}_{s}.json"
        if not os.path.exists(path):
            rows = VENUES[venue](s, now)
            save(path, {str(k): v for k, v in sorted(rows.items())})
            print(venue, s, len(rows), flush=True)


def fetch_official(today):
    """Official open and close. The API returns at most the requested rows, newest first."""
    for s in STOCKS:
        path = f"{RAW}/official/{s}.json"
        if os.path.exists(path):
            continue
        kind = "etf" if s in ("QQQ", "SPY") else "stocks"
        d = get_json(f"https://api.nasdaq.com/api/quote/{s}/historical?assetclass={kind}&fromdate=2025-07-01&todate={today}&limit=600")
        num = lambda x: float(x.replace("$", "").replace(",", ""))
        rows = d["data"]["tradesTable"]["rows"]
        save(path, {datetime.strptime(r["date"], "%m/%d/%Y").strftime("%Y-%m-%d"): (num(r["open"]), num(r["close"])) for r in rows})
        time.sleep(1.5)


def main():
    now = int(time.time() * 1000) // HOUR * HOUR
    fetch_official(time.strftime("%Y-%m-%d"))
    with ThreadPoolExecutor(len(VENUES)) as pool:
        list(pool.map(lambda v: fetch_venue(v, now), VENUES))


if __name__ == "__main__":
    main()
