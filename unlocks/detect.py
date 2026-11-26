"""Find cliff unlocks in a DefiLlama emissions document. Pure functions, no I/O."""
import collections
import statistics

from . import rules as R


def daily_unlocks(doc):
    """Return {day_ts: (total_unlocked, insiders_unlocked)}, non-circulating buckets excluded."""
    cat = doc.get("categories") or {}
    insiders = set(cat.get("insiders", [])) | set(cat.get("privateSale", []))
    skip = set(cat.get("noncirculating", []))
    total, inside = collections.defaultdict(float), collections.defaultdict(float)
    for section in doc["documentedData"]["data"]:
        if section["label"] in skip:
            continue
        prev = 0.0
        for row in section["data"]:
            t = int(row["timestamp"]) // R.DAY * R.DAY
            value = float(row["unlocked"] or 0)
            total[t] += value - prev
            if section["label"] in insiders:
                inside[t] += value - prev
            prev = value
    return {t: (total[t], inside[t]) for t in total}


def cliffs(doc):
    """Cliffs >= CANDIDATE_FRACTION, keeping the largest one within NEIGHBOUR_DAYS."""
    daily = daily_unlocks(doc)
    cum, series = 0.0, []
    for t in sorted(daily):
        step, inside = daily[t]
        if cum > 0 and step > 0:
            series.append((t, step / cum, inside / step))
        cum += step
    frac = {t: f for t, f, _ in series}
    cand = []
    for t, f, ins in series:
        if f < R.CANDIDATE_FRACTION:
            continue
        around = [frac.get(t + k * R.DAY, 0) for k in range(-5, 6) if k]
        if f >= R.CLIFF_VS_MEDIAN * max(1e-9, statistics.median(around)):
            cand.append((t, f, ins))
    out = []
    for t, f, ins in cand:
        bigger = any(t2 != t and abs(t2 - t) <= R.NEIGHBOUR_DAYS * R.DAY and (f2 > f or (f2 == f and t2 < t))
                     for t2, f2, _ in cand)
        if not bigger:
            out.append({"t": t, "fraction": f, "insiders": ins})
    return out


def map_symbols(index, perps):
    """DefiLlama protocols -> Hyperliquid perp names."""
    out = {}
    for x in index:
        price = x.get("tokenPrice") or []
        if not price or not x.get("protocolSlug"):
            continue
        s = (price[0].get("symbol") or "").upper()
        s = {"MATIC": "POL"}.get(s, s)
        coin = s if s in perps else ("k" + s if "k" + s in perps else None)
        if coin and coin not in R.EXCLUDED and coin not in out:
            out[coin] = {"slug": x["protocolSlug"], "name": x["name"]}
    return out
