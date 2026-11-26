"""Download schedules, daily candles and funding into data/raw (about 160 MB, 20-30 minutes)."""
import json
import pathlib
import time

from unlocks import rules as R
from unlocks.api import Api
from unlocks.detect import cliffs, map_symbols

RAW = pathlib.Path(__file__).resolve().parent.parent / "data" / "raw"


def main():
    api = Api()
    (RAW / "e").mkdir(parents=True, exist_ok=True)
    (RAW / "c").mkdir(exist_ok=True)
    perps = {u["name"] for u in api.hl(type="meta")["universe"]}  # delisted perps included on purpose
    mapping = {}
    for coin, m in map_symbols(api.index(), perps).items():
        f = RAW / "e" / f"{coin}.json"
        if not f.exists():
            doc = api.schedule(m["slug"])
            if not doc:
                continue
            f.write_text(json.dumps(doc))
        mapping[coin] = m
    (RAW / "map.json").write_text(json.dumps(mapping))
    for coin in [*mapping, "BTC"]:
        f = RAW / "c" / f"{coin}.json"
        if not f.exists():
            f.write_text(json.dumps(api.hl(type="candleSnapshot", req={
                "coin": coin, "interval": "1d", "startTime": 1672531200000, "endTime": int(time.time() * 1000)})))
            time.sleep(1)
    f = RAW / "btcf.json"
    if not f.exists():
        f.write_text(json.dumps(api.funding("BTC", 1683849600000, int(time.time() * 1000))))
    f = RAW / "fund.json"
    fund = json.loads(f.read_text()) if f.exists() else {}
    for coin in mapping:
        for e in cliffs(json.loads((RAW / "e" / f"{coin}.json").read_text())):
            key = f"{coin}_{e['t']}"
            if e["fraction"] >= 0.05 and key not in fund and 1683849600 < e["t"] < time.time():
                fund[key] = api.funding(coin, (e["t"] - 14 * R.DAY) * 1000, e["t"] * 1000)
                f.write_text(json.dumps(fund))
                time.sleep(1)


if __name__ == "__main__":
    main()
