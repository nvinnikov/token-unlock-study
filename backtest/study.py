"""Event study of token unlocks, 2023-2026. Writes backtest/RESULTS.md and backtest/trades.csv."""
import collections
import csv
import json
import pathlib
import random
import statistics as S
from datetime import datetime, timezone

from unlocks import rules as R
from unlocks.detect import cliffs

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE.parent / "data" / "raw"
COST = 0.004  # four fills: taker fee plus assumed slippage
D = R.DAY


def load():
    mapping = json.loads((RAW / "map.json").read_text())
    raw = {}
    for c in [*mapping, "BTC"]:
        f = RAW / "c" / f"{c}.json"
        if f.exists():
            raw[c] = json.loads(f.read_text())
    close = {c: {int(x["t"] // 1000) + D: float(x["c"]) for x in k} for c, k in raw.items()}  # price at 00:00 UTC
    high = {c: {int(x["t"] // 1000): (float(x["o"]), float(x["h"])) for x in k} for c, k in raw.items()}
    turnover = {c: {int(x["t"] // 1000): float(x["v"]) * float(x["c"]) for x in k} for c, k in raw.items()}
    events = []
    for c in mapping:
        if c not in close or len(close[c]) < R.MIN_HISTORY_DAYS:
            continue
        first, last = min(close[c]), max(close[c])
        for e in cliffs(json.loads((RAW / "e" / f"{c}.json").read_text())):
            if e["t"] - R.MIN_LISTED_BEFORE * D >= first and e["t"] + 14 * D <= last:
                events.append(dict(e, c=c))
    return close, high, turnover, events


def month(e):
    return datetime.fromtimestamp(e["t"], timezone.utc).strftime("%Y-%m")


def year(e):
    return int(month(e)[:4])


def boot(rows, rng, n=2000):
    """90% interval of the mean, resampling whole months. rows: [(event, value)]."""
    g = collections.defaultdict(list)
    for e, v in rows:
        g[month(e)].append(v)
    ks = list(g)
    o = sorted(S.mean([z for k in rng.choices(ks, k=len(ks)) for z in g[k]]) for _ in range(n))
    return o[n // 20], o[-n // 20 - 1]


def main():
    rng = random.Random(7)
    close, high, turnover, events = load()
    B = close["BTC"]
    fund = json.loads((RAW / "fund.json").read_text())
    btcf = json.loads((RAW / "btcf.json").read_text())

    def excess(c, a, b):
        v = [close[c].get(a), close[c].get(b), B.get(a), B.get(b)]
        return None if None in v else v[1] / v[0] - v[3] / v[2]

    pc = lambda x: f"{100 * x:+.1f}%"
    out = ["# Backtest results", "", f"{len(events)} cliff unlocks >= 1%, {len({e['c'] for e in events})} tokens, "
           f"{month(min(events, key=lambda e: e['t']))} to {month(max(events, key=lambda e: e['t']))}.", "",
           "## Token minus BTC, 7 days before the unlock", "",
           "| Size | Events | Mean | Median | Fell | Minus control | 90% interval |", "|---|---|---|---|---|---|---|"]
    for lab, lo, hi in (("1-3%", .01, .03), ("3-10%", .03, .10), (">=10%", .10, 9e9)):
        rows, diff = [], []
        for e in (e for e in events if lo <= e["fraction"] < hi):
            r = excess(e["c"], e["t"] - 7 * D, e["t"])
            if r is None:
                continue
            rows.append(r)
            ctl = []
            for _ in range(60):  # same token, random dates within half a year, the event month excluded
                s = e["t"] + rng.randint(-180, 180) * D
                z = excess(e["c"], s - 7 * D, s) if abs(s - e["t"]) >= 30 * D else None
                if z is not None:
                    ctl.append(z)
            if len(ctl) >= 10:
                diff.append((e, r - S.mean(ctl)))
        a, b = boot(diff, rng)
        out.append(f"| {lab} | {len(rows)} | {pc(S.mean(rows))} | {pc(S.median(rows))} | {sum(x < 0 for x in rows) / len(rows):.0%} "
                   f"| {pc(S.mean([d for _, d in diff]))} | {pc(a)} .. {pc(b)} |")

    out += ["", "## Unlocks >= 10%, other windows (token minus BTC, days relative to the unlock)", "",
            "| Window | Events | Mean | Minus control | 90% interval |", "|---|---|---|---|---|"]
    for a0, b0 in ((-30, 0), (-14, 0), (-7, 0), (0, 1), (0, 7), (0, 14)):
        rows, diff = [], []
        for e in (e for e in events if e["fraction"] >= R.MIN_FRACTION):
            r = excess(e["c"], e["t"] + a0 * D, e["t"] + b0 * D)
            if r is None:
                continue
            rows.append(r)
            ctl = []
            for _ in range(60):
                s = e["t"] + rng.randint(-180, 180) * D
                z = excess(e["c"], s + a0 * D, s + b0 * D) if abs(s - e["t"]) >= 30 * D else None
                if z is not None:
                    ctl.append(z)
            if len(ctl) >= 10:
                diff.append((e, r - S.mean(ctl)))
        a, b = boot(diff, rng)
        out.append(f"| {a0:+d} .. {b0:+d} | {len(rows)} | {pc(S.mean(rows))} | {pc(S.mean([d for _, d in diff]))} | {pc(a)} .. {pc(b)} |")

    trades = []
    for e in (e for e in events if e["fraction"] >= R.MIN_FRACTION):
        a, b, x = e["t"] - 7 * D, e["t"], close[e["c"]]
        w = [(t, r) for t, r in fund.get(f"{e['c']}_{e['t']}", []) if a * 1000 <= t < b * 1000]
        if len(w) < 140 or None in (x.get(a), x.get(b), B.get(a), B.get(b)):
            continue
        fb = lambda end: sum(r for t, r in btcf if a * 1000 <= t < end * 1000)
        tok, btc, ft = x[b] / x[a] - 1, B[b] / B[a] - 1, sum(r for _, r in w)
        row = dict(e, token=tok, btc=btc, funding=ft, hedged=btc - tok + ft - fb(b) - COST, naked=-tok + ft - COST / 2)
        row["adverse"] = max(x[d] for d in range(a + D, b + 1, D) if d in x) / x[a] - 1  # worst daily close against the short
        seen = [turnover[e["c"]][a - k * D] for k in range(1, 8) if a - k * D in turnover[e["c"]]]
        row["volume"] = S.mean(seen) if seen else 0.0  # mean daily USD turnover in the week before entry
        px, end = x[b], b  # 25% stop on daily highs
        for d in range(a, b, D):
            q = high[e["c"]].get(d)
            if q and q[1] >= x[a] * (1 + R.STOP_RISE):
                px, end = max(q[0], x[a] * (1 + R.STOP_RISE)) * (1 + R.STOP_SLIPPAGE), d + D
                break
        row["stopped"] = (B[end] / B[a] - 1) - (px / x[a] - 1) + sum(r for t, r in w if t < end * 1000) - fb(end) - COST
        trades.append(row)

    def line(lab, rows, k):
        v = [r[k] for r in rows]
        a, b = boot([(r, r[k]) for r in rows], rng)
        return (f"| {lab} | {len(v)} | {pc(S.mean(v))} | {pc(S.median(v))} | {sum(x > 0 for x in v) / len(v):.0%} "
                f"| {pc(S.pstdev(v))} | {pc(min(v))} | {pc(a)} .. {pc(b)} |")
    head = ["| | Trades | Mean | Median | Wins | Std | Worst | 90% interval |", "|---|---|---|---|---|---|---|---|"]
    out += ["", "## Net result of unlocks >= 10% (funding and 0.4% costs included, % of the short notional)", "", *head,
            line("hedged with BTC", trades, "hedged"), line("short only", trades, "naked"), line("hedged, 25% stop", trades, "stopped")]
    out += ["", "Hedged, by year:", "", *head] + [line(str(y), [r for r in trades if year(r) == y], "hedged") for y in (2023, 2024, 2025, 2026)]
    out += ["", f"Mean token funding over the week: {100 * S.mean(r['funding'] for r in trades):+.2f}% "
            f"(worst {100 * min(r['funding'] for r in trades):+.1f}%)."]
    m = lambda rows, k: pc(S.mean(r[k] for r in rows))
    top = sorted(trades, key=lambda r: r["hedged"])
    out += ["", f"Hedged mean without the five best trades: {m(top[:-5], 'hedged')}.",
            "", "## Funding paid or received by the short over the week", "", "| Funding | Trades | Net, hedged |", "|---|---|---|"]
    for lab, lo, hi in (("received", 0, 9), ("paid up to 0.5%", -.005, 0), ("paid 0.5-2%", -.02, -.005), ("paid 2-5%", -9, -.02)):
        z = [r for r in trades if lo <= r["funding"] < hi]
        out.append(f"| {lab} | {len(z)} | {m(z, 'hedged')} |")
    out += ["", "## What the BTC leg does", "", "| BTC over the week | Trades | Short only | Hedged |", "|---|---|---|---|"]
    for lab, lo, hi in (("up more than 5%", .05, 9), ("up to +5%", 0, .05), ("down to -5%", -.05, 0), ("down more than 5%", -9, -.05)):
        z = [r for r in trades if lo <= r["btc"] < hi]
        out.append(f"| {lab} | {len(z)} | {m(z, 'naked')} | {m(z, 'hedged')} |")
    (HERE / "RESULTS.md").write_text("\n".join(out) + "\n")
    with open(HERE / "trades.csv", "w", newline="") as f:
        w = csv.writer(f)
        cols = ["fraction", "insiders", "token", "btc", "funding", "hedged", "naked", "stopped", "adverse", "volume"]
        w.writerow(["coin", "unlock", *cols])
        for r in sorted(trades, key=lambda r: r["t"]):
            w.writerow([r["c"], datetime.fromtimestamp(r["t"], timezone.utc).date(), *(round(r[k], 5) for k in cols)])
    print("\n".join(out))


if __name__ == "__main__":
    main()
