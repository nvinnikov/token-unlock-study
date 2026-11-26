"""Thin clients for the public Hyperliquid and DefiLlama endpoints (stdlib only)."""
import gzip
import json
import time
import urllib.request

HL = "https://api.hyperliquid.xyz/info"
LLAMA = "https://defillama-datasets.llama.fi/"


def _open(req, timeout=60, tries=5):
    last = None
    for k in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
        except Exception as e:  # network hiccups: retry, then fail loudly
            last = e
        time.sleep(3 * (k + 1))
    raise RuntimeError(f"request failed: {last}")


class Api:
    def hl(self, **body):
        return _open(urllib.request.Request(HL, json.dumps(body).encode(), {"Content-Type": "application/json"}))

    def llama(self, path):
        return _open(urllib.request.Request(LLAMA + path, headers={"Accept-Encoding": "gzip"}))

    def perps(self):
        return {u["name"] for u in self.hl(type="meta")["universe"] if not u.get("isDelisted")}

    def index(self):
        return self.llama("emissionsIndex")["data"]

    def schedule(self, slug):
        return self.llama("emissions/" + slug)

    def book(self, coin):
        levels = self.hl(type="l2Book", coin=coin)["levels"]
        bids, asks = ([(float(x["px"]), float(x["sz"])) for x in side] for side in levels)
        return bids, asks

    def candles(self, coin, interval, start_ms, end_ms):
        rows = self.hl(type="candleSnapshot",
                       req={"coin": coin, "interval": interval, "startTime": start_ms, "endTime": end_ms}) or []
        return [{"t": int(x["t"]), "o": float(x["o"]), "h": float(x["h"]), "c": float(x["c"])} for x in rows]

    def funding(self, coin, start_ms, end_ms):
        out, t = [], start_ms
        while t < end_ms:
            rows = self.hl(type="fundingHistory", coin=coin, startTime=t, endTime=end_ms)
            if not rows:
                break
            out += [(int(x["time"]), float(x["fundingRate"])) for x in rows]
            if len(rows) < 500:
                break
            t = out[-1][0] + 1
        return out
