"""Portfolio metrics of the backtest, from backtest/trades.csv only. Writes report/METRICS.md."""
import collections
import csv
import math
import pathlib
import random
import statistics as S

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEIGHT = .10  # capital in the short leg of one trade; the same again in BTC


def trades():
    with open(ROOT / "backtest" / "trades.csv") as f:
        return [dict(r, **{k: float(r[k]) for k in r if k not in ("coin", "unlock")}) for r in csv.DictReader(f)]


def monthly(rows, key="hedged", weight=WEIGHT):
    """Every calendar month between the first and the last exit, months without trades included as zero."""
    g = collections.defaultdict(float)
    for r in rows:
        g[r["unlock"][:7]] += weight * r[key]
    y, m = map(int, min(g).split("-"))
    out, last = [], max(g)
    while f"{y:04d}-{m:02d}" <= last:
        out.append((f"{y:04d}-{m:02d}", g.get(f"{y:04d}-{m:02d}", 0.0)))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def sharpe(values, per_year=12):
    return S.mean(values) / S.stdev(values) * math.sqrt(per_year)


def max_drawdown(values):
    """Largest fall from a running peak of the cumulative sum, as a positive number."""
    peak = total = worst = 0.0
    for v in values:
        total += v
        peak = max(peak, total)
        worst = max(worst, peak - total)
    return worst


def beta(y, x):
    mx, my = S.mean(x), S.mean(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)


def clustered_t(rows, key="hedged"):
    """t-statistic of the mean with calendar months as clusters."""
    m = S.mean(r[key] for r in rows)
    g = collections.defaultdict(float)
    for r in rows:
        g[r["unlock"][:7]] += r[key] - m
    n, k = len(rows), len(g)
    return m / math.sqrt(sum(v * v for v in g.values()) / n ** 2 * k / (k - 1))


def expected_best_t(trials, n=4000, seed=3):
    """Mean of the largest |t| of `trials` independent tests with no effect: what luck alone shows."""
    rng = random.Random(seed)
    return S.mean(max(abs(rng.gauss(0, 1)) for _ in range(trials)) for _ in range(n))


def main():
    t = trades()
    pc = lambda x, d=1: f"{100 * x:+.{d}f}%"
    m = [v for _, v in monthly(t)]
    h = sorted(t, key=lambda r: r["unlock"])
    half = len(h) // 2
    out = ["# Portfolio metrics of the unlock backtest", "", "Rebuilt by `python3 -m report.metrics` from `backtest/trades.csv`. In-sample history, "
           f"{len(t)} trades, {min(r['unlock'] for r in t)} to {max(r['unlock'] for r in t)}.", "",
           f"Sizing for this table: {WEIGHT:.0%} of capital in the short and {WEIGHT:.0%} in BTC per trade, both fully funded, no leverage, returns added, not compounded.", "",
           "| Metric | Value |", "|---|---|",
           f"| Mean per trade, % of the short leg | {pc(S.mean(r['hedged'] for r in t))} |",
           f"| Std per trade | {pc(S.stdev(r['hedged'] for r in t))} |",
           f"| t-statistic, months as clusters | {clustered_t(t):.1f} |",
           f"| Sharpe of monthly portfolio returns, annualised | {sharpe(m):.2f} |",
           f"| Months, of which without trades | {len(m)}, {sum(v == 0 for v in m)} |",
           f"| Sum of monthly returns, {len(m)} months | {pc(sum(m))} |",
           f"| Max drawdown, measured at exits | {pc(-max_drawdown(m))} |",
           f"| Beta of the hedged trade to BTC | {beta([r['hedged'] for r in t], [r['btc'] for r in t]):+.2f} |",
           f"| Beta of the short leg alone to BTC | {beta([r['naked'] for r in t], [r['btc'] for r in t]):+.2f} |",
           f"| Trades a month | {len(t) / len(m):.1f} |", "",
           "## Stability", "", "| Part | Trades | Mean | Wins |", "|---|---|---|---|"]
    for lab, rows in (("First half by date", h[:half]), ("Second half", h[half:]), ("Without the best five", sorted(t, key=lambda r: r["hedged"])[:-5]),
                      ("Without the best five tokens", [r for r in t if r["coin"] not in best_tokens(t, 5)]), ("2026 only", [r for r in t if r["unlock"] >= "2026"])):
        out.append(f"| {lab} | {len(rows)} | {pc(S.mean(r['hedged'] for r in rows))} | {sum(r['hedged'] > 0 for r in rows) / len(rows):.0%} |")
    out += ["", "## How much of this is search", "",
            f"Six windows and three size buckets were looked at. The best of 18 independent tests shows |t| of about {expected_best_t(18):.1f} by luck, of 100 about "
            f"{expected_best_t(100):.1f}. The t above is {clustered_t(t):.1f}, but the tests were not independent and the window was chosen after looking.", "",
            "Drawdown is measured at trade exits. The path inside a week is worse: see the worst daily close against the short in `backtest/trades.csv`, column `adverse`.", ""]
    (ROOT / "report" / "METRICS.md").write_text("\n".join(out))
    print("\n".join(out))


def best_tokens(t, n):
    g = collections.defaultdict(float)
    for r in t:
        g[r["coin"]] += r["hedged"]
    return {k for k, _ in sorted(g.items(), key=lambda x: -x[1])[:n]}


if __name__ == "__main__":
    main()
