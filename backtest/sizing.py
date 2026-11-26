"""How the result depends on trade size. Writes backtest/SIZING.md from trades.csv and slippage.csv.

python3 -m backtest.sizing --snapshot   takes a new order book snapshot first
"""
import csv
import pathlib
import statistics as S
import sys
import time
from datetime import datetime, timedelta, timezone

from unlocks import rules as R
from unlocks.api import Api

HERE = pathlib.Path(__file__).resolve().parent
COST = 0.004  # what study.py already subtracts; replaced here by fees plus measured slippage
SIZES = (1_000, 5_000, 10_000, 25_000, 50_000, 100_000)
FRACTIONS = (0.05, 0.10, 0.20, 0.30)


def fill(levels, usd):
    """Average price for a market order of usd notional, None if the visible book is too thin."""
    cost = qty = 0.0
    for price, size in levels:
        take = min(size, (usd - cost) / price)
        qty += take
        cost += take * price
        if usd - cost < 1e-6:
            return cost / qty
    return None


def round_trip(books, usd):
    """Slippage of selling and buying back, from the finest book that is deep enough. None = not enough depth."""
    bids, asks = books[0]
    mid, total = (bids[0][0] + asks[0][0]) / 2, 0.0
    for side, sign in ((0, -1), (1, 1)):
        price = next((p for p in (fill(b[side], usd) for b in books) if p), None)
        if price is None:
            return None
        total += sign * (price / mid - 1)
    return total


def quantile(values, q):
    """Missing depth (None) counts as the worst outcome."""
    z = sorted(float("inf") if v is None else v for v in values)
    return S.median(z) if q == 0.5 else z[min(len(z) - 1, int(q * len(z)))]


def curve(returns, fraction):
    """(total return, deepest drawdown between closed trades) when every trade is fraction of capital per leg."""
    equity = peak = 1.0
    drawdown = 0.0
    for r in returns:
        equity *= 1 + fraction * r
        peak = max(peak, equity)
        drawdown = min(drawdown, equity / peak - 1)
    return equity - 1, drawdown


def concurrent(unlocks, hold=R.HOLD_DAYS):
    """Most positions open at once."""
    h = timedelta(hold)
    return max(sum(o - h <= d - h < o for o in unlocks) for d in unlocks)


def snapshot():
    api = Api()
    live = api.perps()
    coins = sorted({r["coin"] for r in trades()} & live) + ["BTC"]
    extra = [c for c in sys.argv[2:] if c in live and c not in coins]
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    with open(HERE / "slippage.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["taken_utc", "coin", "in_backtest", *SIZES])
        for c in coins + extra:
            books = []
            for figs in (None, 4, 3):  # 20 levels per side each; coarser books reach deeper
                body = {"type": "l2Book", "coin": c, **({"nSigFigs": figs} if figs else {})}
                books.append([[(float(x["px"]), float(x["sz"])) for x in side] for side in api.hl(**body)["levels"]])
                time.sleep(0.15)
            v = [round_trip(books, u) for u in SIZES]
            w.writerow([stamp, c, int(c not in extra), *("" if x is None else round(x, 6) for x in v)])


def trades():
    with open(HERE / "trades.csv") as f:
        return list(csv.DictReader(f))


def report():
    pc = lambda x, n=1: "no depth" if x == float("inf") else f"{100 * x:+.{n}f}%"
    plain = lambda x: "no depth" if x in (None, float("inf")) else f"{100 * x:.2f}%"
    tr = trades()
    with open(HERE / "slippage.csv") as f:
        rows = list(csv.DictReader(f))
    slip = {r["coin"]: {u: (float(r[str(u)]) if r[str(u)] else None) for u in SIZES} for r in rows}
    used = [r["coin"] for r in rows if r["in_backtest"] == "1" and r["coin"] != "BTC"]
    edge = S.mean(float(r["hedged"]) for r in tr) + COST
    edge26 = S.mean(float(r["hedged"]) for r in tr if r["unlock"][:4] == "2026") + COST
    out = ["# Trade size", "", f"Order books: Hyperliquid, {rows[0]['taken_utc']} UTC, {len(used)} tokens of the backtest that still trade.",
           "Market orders, the whole size at once, entry plus exit. Net = result before costs - four taker fees - token and BTC slippage.", "",
           "| Short | Slippage, median | Worse quarter | No depth | Net, 2023-2026 | Net, as in 2026 | Worse quarter, as in 2026 |",
           "|---|---|---|---|---|---|---|"]
    for u in SIZES:
        v = [slip[c][u] for c in used]
        fees = 4 * R.TAKER_FEE + (slip["BTC"][u] or 0)
        mid, bad = quantile(v, .5), quantile(v, .75)
        cell = lambda e, s: "no depth" if s == float("inf") else f"{pc(e - fees - s)} = ${u * (e - fees - s):,.0f}".replace("$-", "-$")
        out.append(f"| ${u:,} | {plain(mid)} | {plain(bad)} | {sum(x is None for x in v)} | {cell(edge, mid)} "
                   f"| {cell(edge26, mid)} | {cell(edge26, bad)} |")
    out += ["", "## Upcoming events", "", "| Token | " + " | ".join(f"${u:,}" for u in SIZES) + " |", "|---|" + "---|" * len(SIZES)]
    out += [f"| {r['coin']} | " + " | ".join(plain(slip[r["coin"]][u]) for u in SIZES) + " |"
            for r in rows if r["coin"] in ("BIGTIME", "ONDO", "GRAM")]

    vol = sorted(float(r["volume"]) for r in tr)
    out += ["", "## Token turnover on Hyperliquid, daily mean of the week before entry", "",
            f"Median ${S.median(vol) / 1e6:.2f}M, thinnest tenth below ${vol[len(vol) // 10] / 1e6:.2f}M. "
            f"1% of that: ${S.median(vol) / 100:,.0f} and ${vol[len(vol) // 10] / 100:,.0f}.", "",
            "| Turnover | Trades | Range | Net, hedged | Wins | Worst |", "|---|---|---|---|---|---|"]
    by, h = sorted(tr, key=lambda r: float(r["volume"])), len(tr) // 3
    for lab, z in (("low", by[:h]), ("middle", by[h:2 * h]), ("high", by[2 * h:])):
        n = [float(r["hedged"]) for r in z]
        out.append(f"| {lab} | {len(z)} | ${float(z[0]['volume']) / 1e6:.1f}M - ${float(z[-1]['volume']) / 1e6:.1f}M | {pc(S.mean(n))} "
                   f"| {sum(x > 0 for x in n) / len(n):.0%} | {pc(min(n))} |")

    days = [datetime.fromisoformat(r["unlock"]) for r in tr]
    years = (days[-1] - days[0]).days / 365.25
    y26 = [float(r["hedged"]) for r in tr if r["unlock"][:4] == "2026"]
    allr = [float(r["hedged"]) for r in tr]
    out += ["", "## Share of capital in the short (the same amount in BTC, no leverage, 0.4% costs)", "",
            f"At most {concurrent(days)} positions were open at once. Worst daily close against the short: "
            f"{pc(max(float(r['adverse']) for r in tr), 0)}. Drawdown counts closed trades only, so it is understated.", "",
            "| Short, share of capital | Per year, 2023-2026 | 2026 so far | Worst trade | Drawdown |", "|---|---|---|---|---|"]
    for f in FRACTIONS:
        total, dd = curve(allr, f)
        out.append(f"| {f:.0%} | {pc((1 + total) ** (1 / years) - 1)} | {pc(curve(y26, f)[0])} | {pc(f * min(allr))} | {pc(dd)} |")
    (HERE / "SIZING.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--snapshot"]:
        snapshot()
    report()
