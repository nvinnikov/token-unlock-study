"""Buy US stocks at the Friday close, sell off-exchange at the weekend. Writes weekend/world/RESULTS.md."""
import collections
import glob
import json
import os
import statistics
import sys
from datetime import datetime, timedelta

from weekend.common import HOUR, UTC, boot, mean, ms, pct, share_up, us_close_hour

RAW = "data/raw/weekend"
TOKENS = ("bybit-token", "gate-token")  # spot tokens trade thinly: lower volume floor, longer look-back
POINTS = {"Sat 04": 28, "Sat 12": 36, "Sat 20": 44, "Sun 12": 60, "Sun 20": 68}  # hours after Friday 00:00 UTC
GAP = .005
COST_PAIR = .003  # four trades plus spreads, assumed
PERIODS = (("all", "2025", "2027"), ("Jul 2025 - Jan 2026", "2025", "2026-02"), ("Feb - Apr 2026", "2026-02", "2026-05"),
           ("May - Aug 2026", "2026-05", "2026-09"), ("Sep - Nov 2026", "2026-09", "2027"))
GAP_PERIODS = (("30 Jan - Apr", "2026-01", "2026-05"), ("May - Jun", "2026-05", "2026-07"),
               ("Jul - Aug", "2026-07", "2026-09"), ("Sep - Nov", "2026-09", "2027"))


def load():
    official, prices = {}, {}
    for f in glob.glob(f"{RAW}/official/*.json"):
        official[os.path.basename(f)[:-5]] = json.load(open(f))
    for f in glob.glob(f"{RAW}/venues/*.json"):
        venue, stock = os.path.basename(f)[:-5].rsplit("_", 1)
        rows = json.load(open(f))
        if rows:  # key: the moment the hourly candle closed
            prices[venue, stock] = {int(k) + HOUR: tuple(v) for k, v in rows.items()}
    return official, prices


def price(candles, venue, t):
    """Last traded price at t. A candle counts only if money changed hands in it."""
    hours, floor = (8, 300) if venue in TOKENS else (3, 500)
    for i in range(hours):
        c = candles.get(t - i * HOUR)
        if c and c[1] >= floor:
            return c[0]
    return None


def fridays(last="2026-11-23"):
    d, out = datetime(2025, 7, 11, tzinfo=UTC), []
    while d.strftime("%Y-%m-%d") < last:
        out.append(d)
        d += timedelta(7)
    return out


def events(official, prices):
    """One row per weekend, venue and stock. Moves are against the official Friday close, less the Friday basis."""
    out = []
    for (venue, stock), candles in sorted(prices.items()):
        days = official.get(stock, {})
        for d in fridays():
            fri, mon = d.strftime("%Y-%m-%d"), (d + timedelta(3)).strftime("%Y-%m-%d")
            if fri not in days or mon not in days:  # exchange holiday on either side
                continue
            close = days[fri][1]
            p = price(candles, venue, ms(d + timedelta(hours=us_close_hour(d))))
            if not p or abs(p / close - 1) > .05:
                continue
            row = {"week": fri, "venue": venue, "stock": stock, "hold": days[mon][0] / close - 1}
            for name, hours in POINTS.items():
                q = price(candles, venue, ms(d + timedelta(hours=hours)))
                row[name] = q / close - p / close if q else None
            out.append(row)
    return out


def by_week(rows, point):
    groups = collections.defaultdict(list)
    for r in rows:
        if r[point] is not None:
            groups[r["week"]].append(r[point])
    return {w: mean(v) for w, v in groups.items()}


def venue_table(ev):
    out = ["| Venue | Weekends | Stocks | " + " | ".join(POINTS) + " | Sunday, weekends up |", "|---|---|---|" + "---|" * (len(POINTS) + 1)]
    for venue in sorted({r["venue"] for r in ev}):
        rows = [r for r in ev if r["venue"] == venue]
        cells = []
        for p in POINTS:
            z = [(r["week"], r[p]) for r in rows if r[p] is not None]
            a, b = boot(z)
            cells.append(f"{pct(mean(v for _, v in z))} [{pct(a)}, {pct(b)}]")
        weeks = by_week(rows, "Sun 20")
        out.append(f"| {venue} | {len(weeks)} | {len({r['stock'] for r in rows})} | " + " | ".join(cells) + f" | {share_up(list(weeks.values()))} |")
    return out


def stock_weeks(ev):
    """stock -> week -> (Sunday move averaged over venues, move to the Monday open)."""
    g = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in ev:
        if r["Sun 20"] is not None:
            g[r["stock"]][r["week"]].append((r["Sun 20"], r["hold"]))
    return {s: {w: (mean(x for x, _ in v), v[0][1]) for w, v in weeks.items()} for s, weeks in g.items()}


def period_table(sw):
    weeks = collections.defaultdict(list)
    for per in sw.values():
        for w, v in per.items():
            weeks[w].append(v)
    weeks = {w: v for w, v in weeks.items() if len(v) >= 5}
    out = ["| Period | Weekends | Sell Sunday 20:00 UTC | Up | Wait for the Monday open |", "|---|---|---|---|---|"]
    for name, a, z in PERIODS:
        k = sorted(w for w in weeks if a <= w < z)
        sun, hold = [mean(x for x, _ in weeks[w]) for w in k], [mean(y for _, y in weeks[w]) for w in k]
        lo, hi = boot(list(enumerate(sun)))
        out.append(f"| {name} | {len(k)} | {pct(mean(sun))} [{pct(lo)}, {pct(hi)}] | {share_up(sun)} | {pct(mean(hold))} |")
    return out


def stock_table(sw, min_weeks=24):
    rows = []
    for s, weeks in sw.items():
        if len(weeks) < min_weeks:
            continue
        k = sorted(weeks)
        v, mid = [weeks[w][0] for w in k], k[len(k) // 2]
        t = mean(v) / (statistics.stdev(v) / len(v) ** .5)
        rows.append((t, s, k, v, mean(weeks[w][0] for w in k if w < mid), mean(weeks[w][0] for w in k if w >= mid), mean(weeks[w][1] for w in k)))
    out = ["| Stock | Weekends | Sell Sunday | Up | First half | Second half | Wait for Monday | t |", "|---|---|---|---|---|---|---|---|"]
    for t, s, k, v, a, b, h in sorted(rows, reverse=True):
        out.append(f"| {s} | {len(k)} | {pct(mean(v))} | {share_up(v)} | {pct(a)} | {pct(b)} | {pct(h)} | {t:.1f} |")
    return out


def traded(candles, t, floor):
    c = candles.get(t) if candles else None
    return c[0] if c and c[1] >= floor else None


def gap_events(official, prices, floor=20000):
    """First moment in a weekend when two perp venues differ by GAP. Entry one hour later, exit Monday after the open."""
    perps, out = sorted({v for v, _ in prices if v not in TOKENS}), []
    for d in fridays():
        week = d.strftime("%Y-%m-%d")
        t_fri = ms(d + timedelta(hours=us_close_hour(d)))
        t_mon = ms(d + timedelta(days=3, hours=us_close_hour(d + timedelta(3)) - 5))
        for stock in sorted(official):
            if week not in official[stock]:
                continue
            for hours in range(26, 72):
                t, best = ms(d + timedelta(hours=hours)), None
                for i, x in enumerate(perps):
                    for y in perps[i + 1:]:
                        a = [traded(prices.get((x, stock)), u, floor) for u in (t_fri, t, t + HOUR, t_mon)]
                        b = [traded(prices.get((y, stock)), u, floor) for u in (t_fri, t, t + HOUR, t_mon)]
                        if not all(a) or not all(b):
                            continue
                        base, now, later, end = (p / q - 1 - (a[0] / b[0] - 1) for p, q in zip(a, b))
                        if abs(now) >= GAP and (best is None or abs(now) > abs(best[0])):
                            best = (now, later, end, x, y)
                if best:
                    sign = 1 if best[0] > 0 else -1
                    out.append({"week": week, "stock": stock, "pnl": sign * (best[1] - best[2]), "pair": best[3:]})
                    break
    return out


def gap_table(gaps):
    out = ["| 2026 | Events | Weekends with events | Gross | Median | Above 0.3% |", "|---|---|---|---|---|---|"]
    for name, a, z in (("all", "2026", "2027"),) + GAP_PERIODS:
        g = [e for e in gaps if a <= e["week"] < z]
        if g:
            v = [e["pnl"] for e in g]
            out.append(f"| {name} | {len(g)} | {len({e['week'] for e in g})} | {pct(mean(v))} | {pct(statistics.median(v))} | {100 * sum(x > COST_PAIR for x in v) / len(v):.0f}% |")
    return out


def main():
    official, prices = load()
    ev = events(official, prices)
    sw = stock_weeks(ev)
    out = ["# Weekend, world: tables", "", "Rebuilt by `python3 -m weekend.world.study`. Square brackets: 95% interval, whole weekends resampled. Before costs.", "",
           "## Move from the official Friday close, by venue (UTC)", "", *venue_table(ev), "",
           "## Sell on Sunday or wait for Monday, all stocks", "", *period_table(sw), "",
           "## Stocks with at least 24 weekends", "", *stock_table(sw), "",
           "## Two perp venues differ by 0.5% or more, entry one hour later", "", *gap_table(gap_events(official, prices)), ""]
    with open("weekend/world/RESULTS.md", "w") as f:
        f.write("\n".join(out))
    json.dump(by_week([r for r in ev if r["venue"] not in ("gate-token", "bybit-perp")], "Sun 20"), open(f"{RAW}/world_sunday.json", "w"))
    sys.stdout.write("\n".join(out))


if __name__ == "__main__":
    main()
