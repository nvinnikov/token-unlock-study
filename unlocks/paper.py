"""Paper trader: short a token 7 days before a large unlock, long BTC for the same notional.

Runs from cron. State lives in paper/*.json so that every decision is a git commit.
Three books share the same entry fills:
  primary  - hedged, no stop, no filter (replicates the backtest; used for the evaluation)
  naked    - short leg only
  tradable - hedged, 25% stop, skipped if shorts paid > 4% over the previous 24h
"""
import json
import pathlib
import statistics
import sys
import time
from datetime import datetime, timezone

from . import rules as R
from .api import Api
from .detect import cliffs, map_symbols

ROOT = pathlib.Path(__file__).resolve().parent.parent / "paper"
REFRESH = 20 * 3600
LOOKAHEAD = 120 * R.DAY


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


def fill(levels, usd=None, qty=None):
    """Walk the book. Returns (vwap, qty, complete). A thin book is filled at last level +-0.5% and flagged."""
    got = cost = 0.0
    buying = len(levels) > 1 and levels[0][0] < levels[-1][0]
    for px, sz in levels:
        want = (usd - cost) / px if usd is not None else qty - got
        take = min(sz, want)
        got, cost = got + take, cost + take * px
        if (usd is not None and usd - cost < 1e-6) or (qty is not None and qty - got < 1e-12):
            return cost / got, got, True
    px = levels[-1][0] * (1.005 if buying else 0.995)
    rest = (usd - cost) / px if usd is not None else qty - got
    got, cost = got + rest, cost + rest * px
    return cost / got, got, False


def funding_usd(rates, prices, qty, start_ms, end_ms):
    """Sum of rate * qty * price over hourly payments in (start, end]; positive = longs pay shorts."""
    total = 0.0
    for t, rate in rates:
        if start_ms < t <= end_ms:
            hour = t // 3600000 * 3600000
            # quiet markets can miss an hourly candle: use the last price within 24h
            px = next((prices[hour - k * 3600000] for k in range(25) if hour - k * 3600000 in prices), None)
            if px is None:
                raise ValueError(f"no price for funding hour {hour}")
            total += rate * qty * px
    return total


def find_stop(candles, entry_ms, end_ms, stop_px):
    """First 15m candle fully after entry whose high touches the stop. Returns (time_ms, price) or None."""
    for c in candles:
        if entry_ms <= c["t"] < end_ms and c["h"] >= stop_px:
            return c["t"] + 900000, max(c["o"], stop_px) * (1 + R.STOP_SLIPPAGE)
    return None


def pnl(pos, token_px, btc_px, fund_token, fund_btc, hedged=True):
    """USD result of one book. fund_* are longs-pay-shorts sums for our quantities."""
    q, bq = pos["qty"], pos["btc_qty"]
    out = {
        "token": q * (pos["entry_px"] - token_px),
        "funding_token": fund_token,
        "btc": bq * (btc_px - pos["btc_entry_px"]) if hedged else 0.0,
        "funding_btc": -fund_btc if hedged else 0.0,
        "fees": -R.TAKER_FEE * (q * (pos["entry_px"] + token_px)
                                + (bq * (pos["btc_entry_px"] + btc_px) if hedged else 0.0)),
    }
    out["net"] = sum(out.values())
    out["net_pct"] = out["net"] / R.NOTIONAL
    return {k: round(v, 6) for k, v in out.items()}


def refresh_calendar(api, cal, now):
    perps = api.perps()
    mapping = map_symbols(api.index(), perps)
    seen, docs = set(), 0
    for coin, m in sorted(mapping.items()):
        doc = api.schedule(m["slug"])
        if not doc:
            continue
        docs += 1
        for c in cliffs(doc):
            if c["fraction"] < R.MIN_FRACTION or not now - R.DAY < c["t"] < now + LOOKAHEAD:
                continue
            key = f"{coin}:{c['t']}"
            seen.add(key)
            old = cal["events"].get(key)
            ev = old or {"coin": coin, "t": c["t"], "unlock": iso(c["t"]), "slug": m["slug"],
                         "first_seen": now, "first_fraction": round(c["fraction"], 4)}
            ev.update(fraction=round(c["fraction"], 4), insiders=round(c["insiders"], 4), dropped_at=None)
            cal["events"][key] = ev
    if docs < 50:  # a broken upstream must not look like "no events"
        raise RuntimeError(f"only {docs} schedules fetched")
    for key, ev in cal["events"].items():
        if key not in seen and ev["t"] > now and not ev.get("dropped_at"):
            ev["dropped_at"] = now
    cal.update(refreshed=now, schedules=docs, perps=len(perps))


def eligible(api, coin, t, now):
    first = api.candles(coin, "1d", int((now - 400 * R.DAY) * 1000), int(now * 1000))
    if len(first) < R.MIN_HISTORY_DAYS:
        return "short price history"
    if t - R.MIN_LISTED_BEFORE * R.DAY < first[0]["t"] / 1000:
        return "listed too recently"
    return None


def open_position(api, ev, now):
    coin, ms = ev["coin"], int(now * 1000)
    bids, asks = api.book(coin)
    px, qty, ok = fill(bids, usd=R.NOTIONAL)
    bbids, basks = api.book("BTC")
    bpx, bqty, bok = fill(basks, usd=R.NOTIONAL)
    prev = sum(r for _, r in api.funding(coin, ms - R.DAY * 1000, ms))
    skip = "funding" if prev < R.MAX_FUNDING_24H else None
    mid = (bids[0][0] + asks[0][0]) / 2
    return {"key": f"{coin}:{ev['t']}", "coin": coin, "unlock_t": ev["t"], "unlock": iso(ev["t"]),
            "fraction": ev["fraction"], "insiders": ev["insiders"], "first_seen": ev["first_seen"],
            "rules": R.VERSION, "status": "open", "entry_ms": ms, "entry": iso(now),
            "entry_delay_min": round((now - (ev["t"] - R.HOLD_DAYS * R.DAY)) / 60),
            "entry_px": px, "qty": qty, "entry_slippage_bps": round((mid - px) / mid * 1e4, 1),
            "btc_entry_px": bpx, "btc_qty": bqty, "full_depth": ok and bok,
            "funding_prev_24h": round(prev, 6), "tradable_skipped": skip}


def settle(api, pos, end_ms, token_px, btc_px):
    start = pos["entry_ms"]
    rt, rb = api.funding(pos["coin"], start, end_ms), api.funding("BTC", start, end_ms)
    lo = start - 25 * 3600000
    hours = lambda c: {x["t"]: x["c"] for x in api.candles(c, "1h", lo, end_ms)}
    pt, pb = hours(pos["coin"]), hours("BTC")
    f = lambda e: (funding_usd(rt, pt, pos["qty"], start, e), funding_usd(rb, pb, pos["btc_qty"], start, e))
    ft, fb = f(end_ms)
    books = {"primary": pnl(pos, token_px, btc_px, ft, fb), "naked": pnl(pos, token_px, btc_px, ft, fb, hedged=False)}
    if pos["tradable_skipped"]:
        books["tradable"] = None
    else:
        hit = find_stop(api.candles(pos["coin"], "15m", start, end_ms), start, end_ms, pos["entry_px"] * (1 + R.STOP_RISE))
        if hit:
            t, px = hit
            bt = pb.get(min(t, end_ms) // 3600000 * 3600000) or btc_px
            books["tradable"] = dict(pnl(pos, px, bt, *f(min(t, end_ms))), stopped=iso(t / 1000))
        else:
            books["tradable"] = books["primary"]
    return books


def control(api, coin, t, now):
    """Mean 7-day (token - BTC) return of the same token on earlier days, [-180, -30] before the unlock."""
    a, b = int((t - 190 * R.DAY) * 1000), int((t - 20 * R.DAY) * 1000)
    x, y = ({c["t"] // 86400000: c["c"] for c in api.candles(k, "1d", a, b)} for k in (coin, "BTC"))
    d0 = t // R.DAY
    r = [x[d + 7] / x[d] - y[d + 7] / y[d] for d in range(d0 - 180, d0 - 36)
         if all(d + k in z for k in (0, 7) for z in (x, y))]
    return round(statistics.mean(r), 6) if len(r) >= 10 else None


def close_position(api, pos, now):
    ms = int(now * 1000)
    _, asks = api.book(pos["coin"])
    bbids, _ = api.book("BTC")
    px, _, ok = fill(asks, qty=pos["qty"])
    bpx, _, bok = fill(bbids, qty=pos["btc_qty"])
    pos.update(status="closed", exit_ms=ms, exit=iso(now), exit_px=px, btc_exit_px=bpx,
               exit_delay_min=round((now - pos["unlock_t"]) / 60), full_depth=pos["full_depth"] and ok and bok,
               books=settle(api, pos, ms, px, bpx), control=control(api, pos["coin"], pos["unlock_t"], now))


def step(api, cal, positions, now):
    """One cron tick. Returns True if anything worth committing changed."""
    changed = False
    # exits first: a broken calendar source must never block closing a position
    for pos in positions:
        if pos["status"] == "open" and now >= pos["unlock_t"]:
            close_position(api, pos, now)
            changed = True
    if now - cal.get("refreshed", 0) >= REFRESH:
        try:
            refresh_calendar(api, cal, now)
            cal.pop("refresh_error", None)
        except Exception as e:  # keep trading on the last known calendar; main() exits non-zero
            cal["refresh_error"] = f"{iso(now)} {e}"
        changed = True
    known = {p["key"] for p in positions}
    busy = {p["coin"] for p in positions if p["status"] == "open"}
    for key, ev in sorted(cal["events"].items(), key=lambda kv: kv[1]["t"]):
        entry_t = ev["t"] - R.HOLD_DAYS * R.DAY
        if key in known or entry_t < R.START or now < entry_t or now >= ev["t"] or ev.get("dropped_at"):
            continue
        if now >= entry_t + R.ENTRY_WINDOW:
            why = "schedule appeared late" if ev["first_seen"] > entry_t else "no run inside the entry window"
        elif ev["coin"] in busy:
            why = "position already open"
        else:
            why = eligible(api, ev["coin"], ev["t"], now)
        if why:
            positions.append({"key": key, "coin": ev["coin"], "unlock_t": ev["t"], "unlock": iso(ev["t"]),
                              "fraction": ev["fraction"], "rules": R.VERSION, "status": "not traded",
                              "reason": why, "recorded": iso(now)})
        else:
            positions.append(open_position(api, ev, now))
            busy.add(ev["coin"])
        changed = True
    return changed


def pct(x):
    return "-" if x is None else f"{100 * x:+.1f}%"


def report(cal, positions, now, marks=None):
    closed = [p for p in positions if p["status"] == "closed"]
    L = ["# Paper trading report", "",
         f"Updated {iso(now)} UTC. Rules {R.VERSION}. Closed events: {len(closed)} of {R.EVALUATE_AT} needed.", ""]
    if closed:
        L += ["| Book | Trades | Mean | Median | Wins | Worst |", "|---|---|---|---|---|---|"]
        for b in ("primary", "naked", "tradable"):
            r = [p["books"][b]["net_pct"] for p in closed if p["books"][b]]
            if r:
                L.append(f"| {b} | {len(r)} | {pct(statistics.mean(r))} | {pct(statistics.median(r))} "
                         f"| {sum(x > 0 for x in r)} | {pct(min(r))} |")
        L.append("")
    L += ["## Open", "", "| Token | Unlock | Size | Entry (UTC) | Entry price | Funding prev 24h | Primary now | Tradable |",
          "|---|---|---|---|---|---|---|---|"]
    for p in (p for p in positions if p["status"] == "open"):
        m = (marks or {}).get(p["key"])
        t = "skipped" if p["tradable_skipped"] else (pct(m["tradable"]["net_pct"]) if m else "-")
        L.append(f"| {p['coin']} | {p['unlock']} | {p['fraction']:.0%} | {p['entry']} | {p['entry_px']:.6g} "
                 f"| {pct(p['funding_prev_24h'])} | {pct(m['primary']['net_pct']) if m else '-'} | {t} |")
    L += ["", "## Closed", "", "| Token | Unlock | Size | Primary | Naked | Tradable | Funding, $ | Control |",
          "|---|---|---|---|---|---|---|---|"]
    for p in closed:
        b = p["books"]
        g = lambda k: pct(b[k]["net_pct"]) if b[k] else "skipped"
        L.append(f"| {p['coin']} | {p['unlock']} | {p['fraction']:.0%} | {g('primary')} | {g('naked')} | {g('tradable')} "
                 f"| {b['primary']['funding_token']:+.2f} | {pct(p['control'])} |")
    L += ["", "## Not traded", "", "| Token | Unlock | Reason |", "|---|---|---|"]
    L += [f"| {p['coin']} | {p['unlock']} | {p['reason']} |" for p in positions if p["status"] == "not traded"]
    L += ["", "## Upcoming", "", "| Token | Unlock | Planned entry | Size | Insiders | First seen |", "|---|---|---|---|---|---|"]
    known = {p["key"] for p in positions}
    for k, e in sorted(cal["events"].items(), key=lambda kv: kv[1]["t"]):
        entry = e["t"] - R.HOLD_DAYS * R.DAY
        if k not in known and entry >= R.START and e["t"] > now and not e.get("dropped_at"):
            L.append(f"| {e['coin']} | {e['unlock']} | {iso(entry)} | {e['fraction']:.0%} | {e['insiders']:.0%} | {iso(e['first_seen'])} |")
    return "\n".join(L) + "\n"


def load(name, default):
    f = ROOT / name
    return json.loads(f.read_text()) if f.exists() else default


def main():
    now, api = time.time(), Api()
    cal, positions = load("calendar.json", {"events": {}}), load("positions.json", [])
    if "--refresh" in sys.argv:
        cal["refreshed"] = 0
    changed = step(api, cal, positions, now)
    print(f"{iso(now)} changed={changed} events={len(cal['events'])} positions={len(positions)}")
    if not changed:
        return 0
    error = cal.get("refresh_error")
    marks = {}
    for p in positions:
        if p["status"] == "open" and now * 1000 - p["entry_ms"] > 3600000:
            _, asks = api.book(p["coin"])
            bids, _ = api.book("BTC")
            marks[p["key"]] = settle(api, p, int(now * 1000), fill(asks, qty=p["qty"])[0], fill(bids, qty=p["btc_qty"])[0])
    ROOT.mkdir(exist_ok=True)
    (ROOT / "calendar.json").write_text(json.dumps(cal, indent=1, sort_keys=True) + "\n")
    (ROOT / "positions.json").write_text(json.dumps(positions, indent=1) + "\n")
    (ROOT / "REPORT.md").write_text(report(cal, positions, now, marks))
    if error:
        print("calendar refresh failed:", error)
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
