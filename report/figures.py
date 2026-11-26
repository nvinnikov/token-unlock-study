"""Two static SVG figures for the README, standard library only. Needs data/raw for the event path (python3 -m backtest.fetch)."""
import math
import pathlib
import random
import statistics as S

from report.metrics import trades

HERE = pathlib.Path(__file__).resolve().parent
W, H, L, R_, T, B = 900, 420, 64, 220, 74, 46
CSS = """
  .bg{fill:#fcfcfb}.ink{fill:#0b0b0b}.mut{fill:#52514e}.grid{stroke:#e3e2de;stroke-width:1}.zero{stroke:#b5b4ae;stroke-width:1}
  .s1{stroke:#2a78d6}.s2{stroke:#eb6834}.d1{fill:#2a78d6}.d2{fill:#eb6834}.w{fill:#2a78d6;opacity:.10}.ring{stroke:#fcfcfb;stroke-width:2}
  text{font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
  @media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.ink{fill:#f0efec}.mut{fill:#c3c2b7}.grid{stroke:#333331}.zero{stroke:#6b6a64}
  .s1{stroke:#3987e5}.s2{stroke:#d95926}.d1{fill:#3987e5}.d2{fill:#d95926}.w{fill:#3987e5}.ring{stroke:#1a1a19}}"""


def ticks(lo, hi, n=5):
    """Round steps covering [lo, hi], in whole percents, always through zero."""
    step = next(x for x in (.01, .02, .05, .1, .2, .5, 1) if x >= (hi - lo) / n)
    first = math.floor(lo / step + 1e-9)
    return [round(k * step, 6) for k in range(first, math.ceil(hi / step - 1e-9) + 1)]


def svg(title, subtitle, xs, series, xlabels, ylabel, desc):
    """series: [(css number, name, values)]. xs are positions; one y axis."""
    every = [v for _, _, vs in series for v in vs]
    lo, hi = min(every + [0]), max(every + [0])
    tk = ticks(lo, hi)
    y0, y1 = tk[0], tk[-1]
    X = lambda x: L + (x - xs[0]) / (xs[-1] - xs[0]) * (W - L - R_)
    Y = lambda v: T + (y1 - v) / (y1 - y0) * (H - T - B)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{desc}"><style>{CSS}</style>',
         f'<rect class="bg" width="{W}" height="{H}" rx="8"/>',
         f'<text class="ink" x="{L - 40}" y="30" font-size="17" font-weight="600">{title}</text>',
         f'<text class="mut" x="{L - 40}" y="51" font-size="13">{subtitle}</text>']
    for v in tk:
        o.append(f'<line class="{"zero" if v == 0 else "grid"}" x1="{L}" x2="{W - R_}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>')
        o.append(f'<text class="mut" x="{L - 8}" y="{Y(v) + 4:.1f}" font-size="12" text-anchor="end">{"0%" if v == 0 else f"{100 * v:+.0f}%"}</text>')
    for x, lab in xlabels:
        o.append(f'<text class="mut" x="{X(x):.1f}" y="{H - B + 20}" font-size="12" text-anchor="middle">{lab}</text>')
    o.append(f'<text class="mut" x="{(L + W - R_) / 2:.0f}" y="{H - 8}" font-size="12" text-anchor="middle">{ylabel}</text>')
    if len(series) > 1:  # legend
        for i, (n, name, _) in enumerate(series):
            o.append(f'<rect class="d{n}" x="{W - R_ + 14}" y="{T + i * 22:.0f}" width="12" height="4" rx="2"/><text class="mut" x="{W - R_ + 32}" y="{T + i * 22 + 6:.0f}" font-size="12">{name}</text>')
    for n, name, vs in series:
        if len(series) == 1:
            o.append(f'<path class="w" d="M{X(xs[0]):.1f},{Y(0):.1f} ' + " ".join(f"L{X(x):.1f},{Y(v):.1f}" for x, v in zip(xs, vs)) + f' L{X(xs[-1]):.1f},{Y(0):.1f} Z"/>')
        o.append(f'<path class="s{n}" fill="none" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" d="M' + " L".join(f"{X(x):.1f},{Y(v):.1f}" for x, v in zip(xs, vs)) + '"/>')
        o.append(f'<circle class="d{n} ring" cx="{X(xs[-1]):.1f}" cy="{Y(vs[-1]):.1f}" r="5"/><text class="ink" x="{X(xs[-1]) + 11:.1f}" y="{Y(vs[-1]) + 4:.1f}" font-size="13" font-weight="600">{100 * vs[-1]:+.1f}%</text>')
    return "\n".join(o + ["</svg>"]) + "\n"


def event_path(days=range(-14, 8), seed=7):
    """Mean cumulative move of the token against BTC since day -14: unlocks of 10%+ and the same tokens on random dates."""
    from backtest.study import D, load
    from unlocks import rules as R
    close, _, _, events = load()
    rng, btc = random.Random(seed), close["BTC"]

    def path(c, t):
        a = t + days[0] * D
        v = [(close[c].get(t + k * D), btc.get(t + k * D)) for k in days]
        if close[c].get(a) is None or btc.get(a) is None or any(None in x for x in v):
            return None
        return [x / close[c][a] - b / btc[a] for x, b in v]
    real, ctl = [], []
    for e in (e for e in events if e["fraction"] >= R.MIN_FRACTION):
        p = path(e["c"], e["t"])
        if p is None:
            continue
        mine = []
        for _ in range(60):
            s = e["t"] + rng.randint(-180, 180) * D
            q = path(e["c"], s) if abs(s - e["t"]) >= 30 * D else None
            if q:
                mine.append(q)
        if len(mine) >= 10:
            real.append(p)
            ctl.append([S.mean(z[i] for z in mine) for i in range(len(p))])
    return list(days), [S.mean(x[i] for x in real) for i in range(len(real[0]))], [S.mean(x[i] for x in ctl) for i in range(len(ctl[0]))], len(real)


def main():
    days, real, ctl, n = event_path()
    (HERE / "event_path.svg").write_text(svg(
        "Most of the fall comes in the week before the unlock", f"Mean move against BTC since day -14, {n} unlocks of 10% and more, 2023 to 2026, before costs. Window chosen after looking.",
        days, [(1, "Around an unlock", real), (2, "Same tokens, random dates", ctl)], [(d, f"{d:+d}" if d else "0") for d in (-14, -7, 0, 7)],
        "Days relative to the unlock. The trade is open from -7 to 0.", "Mean token return against BTC around large unlocks compared with random dates"))
    t = sorted(trades(), key=lambda r: r["unlock"])
    total, cum = 0.0, []
    for r in t:
        total += .10 * r["hedged"]
        cum.append(total)
    yr = [(i, r["unlock"][:4]) for i, r in enumerate(t) if i == 0 or r["unlock"][:4] != t[i - 1]["unlock"][:4]]
    (HERE / "cumulative.svg").write_text(svg(
        "Backtest, cumulative return on capital", f"{len(t)} trades in order of exit, 10% of capital in each short, added without compounding, after costs and funding",
        list(range(len(t))), [(1, "Hedged", cum)], yr, "Trades in order of exit; the label marks the first trade of a year. In-sample.", "Cumulative backtest return of 86 hedged trades"))
    print(n, "events;", f"{100 * real[-1]:.1f}% vs control {100 * ctl[-1]:.1f}%; cum {100 * cum[-1]:.1f}%")


if __name__ == "__main__":
    main()
