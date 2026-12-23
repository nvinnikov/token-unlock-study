# Token unlocks: an event study with frozen rules

| | |
|---|---|
| **Purpose** | Money first: decide, with rules frozen in advance, whether this trade deserves capital. The repository is also a public, timestamped record of the method. |
| **Question** | Does a BTC-hedged short in the week before a cliff unlock of 10% or more pay after funding and costs? |
| **Status** | Paper trading since 2026-11-25, rules v1, no real money. The live count of closed events is in [paper/REPORT.md](paper/REPORT.md). |
| **Verdict** | Not decided. In-sample backtest +6.3% per trade; 2026 alone is not distinguishable from zero. |
| **Decision** | After 20 closed paper events, by the three conditions in [RULES.md](RULES.md). At the 2026 event rate (15 events in January to October, 4 of them after June) that takes 13 to 20 months: late 2027 to mid 2028. Twenty events can confirm about +5% per trade, not an effect the size of 2026 (+2.6%). |
| **Runs** | Paper trader on GitHub Actions, scheduled every 3 hours; in November 2026 GitHub started it every 7 to 12 hours. |
| **Conclusions** | [CLAIMS.md](CLAIMS.md) |

Does shorting a token before a large scheduled unlock pay, after funding and costs? Everything here is reproducible from public data and the standard library.

This public repository starts from the research repo as it stood on 2026-11-26; the rules in [RULES.md](RULES.md) were frozen on 2026-11-25, before the first paper trade. From here on every paper-trading step is committed by GitHub Actions, so its timestamp is public.

## In short

- **Event study in Python, reproducible:** 786 events, 68 tokens, 2023-2026.
- **Hedged short before unlocks of 10% and more:** +6.3% per trade net of funding and costs in the backtest (86 trades, month-clustered t 4.0, BTC beta -0.06).
- **2026 alone is not distinguishable from zero.**
- **Trading and decision rules were frozen before paper trading;** paper fills walk the live order book.
- **7 other ideas tested and rejected,** with numbers: [REJECTED](docs/REJECTED.md).

![Mean move against BTC around unlocks of 10% and more](report/event_path.svg)

| | Backtest 2023-2026 | Read |
|---|---|---|
| Trades, unlocks of 10% and more | 86 | [trades.csv](backtest/trades.csv) |
| Net per trade, % of the short leg, after funding and 0.4% costs | **+6.3%**, 78% winners | [RESULTS](backtest/RESULTS.md) |
| t-statistic, months as clusters | 4.0 | [METRICS](report/METRICS.md) |
| Sharpe of monthly returns, 10% of capital per short, no leverage | 1.96 | [METRICS](report/METRICS.md) |
| Max drawdown, measured at exits | -5.4% | [METRICS](report/METRICS.md) |
| Beta of the hedged trade to BTC | -0.06 | [METRICS](report/METRICS.md) |
| **2026 alone, 15 trades** | **+2.6%, 90% interval -1.8% to +7.4%** | the weak point |

The table is in-sample. The effect was found and measured on the same history, the 7-day window was chosen after looking at six, and the last year does not differ from zero.
That is why the rules were frozen before the first paper trade, and why the decision is written down in advance.

![Cumulative return of the backtest](report/cumulative.svg)

## The same study in alpha-research terms

| | Here |
|---|---|
| **Hypothesis** | Large holders know the date. If they sell or hedge before it, the token is weak in the week before a cliff unlock |
| **Signal** | Scheduled cliff of at least 10% of the supply unlocked so far; DefiLlama emissions, refreshed daily, later edits of a schedule are visible |
| **Universe** | Tokens with a Hyperliquid perpetual, listed 45+ days, majors excluded: 68 tokens, 786 cliffs of at least 1% |
| **Neutralisation** | Long BTC against every short. Beta of the short alone -1.04, of the pair -0.06 |
| **Horizon, turnover** | Seven days, about two trades a month in the history |
| **Costs** | Funding paid or received hour by hour; 0.4% per round trip assumed in the backtest, measured on live order books in paper trading |
| **Capacity** | Slippage on live books by size: [SIZING](backtest/SIZING.md). Nearly proportional up to about $10,000 |
| **Control** | Same token, random dates; block bootstrap by calendar month |
| **Out of sample** | 20 closed paper events, rules and decision in [RULES](RULES.md). Nothing changes until then |

## How the work is done

- **Rules before results.** [RULES.md](RULES.md) names three conditions that must all hold, and what closes the idea.
- **Controls, not charts.** Random dates, random timing, shuffled weeks: an effect has to beat them, not zero.
- **Clusters.** Events bunch in time, so intervals resample whole months or weekends.
- **Prices you can trade.** Paper fills walk the order book; a last trade is not counted as a price.
- **Costs first.** Fees, funding and spread decide whether an effect is an idea.
- **Errors are kept.** When a filter or an estimate turned out wrong, the number was corrected and the mistake written down.
- **Rejections are results.** [REJECTED](docs/REJECTED.md) lists what was tested and dropped, with numbers.

## Read

| | |
|---|---|
| Research note | [docs/RESEARCH.md](docs/RESEARCH.md) |
| Backtest tables | [backtest/RESULTS.md](backtest/RESULTS.md), [report/METRICS.md](report/METRICS.md) |
| Paper trading | [paper/REPORT.md](paper/REPORT.md), [RULES.md](RULES.md) |
| Weekend trading, a separate study | [weekend/README.md](weekend/README.md) |
| Ideas that did not work | [docs/REJECTED.md](docs/REJECTED.md) |

## Run

Python 3.9+, standard library only.

```bash
python3 -m unittest            # tests
python3 -m backtest.fetch      # downloads about 160 MB into data/raw
python3 -m backtest.study      # rebuilds backtest/RESULTS.md and trades.csv
python3 -m report.metrics      # rebuilds report/METRICS.md
python3 -m report.figures      # rebuilds the two figures
python3 -m unlocks.paper       # one paper-trading tick, no orders
```

## Limits

- Schedules come from today's DefiLlama database and may have been edited after the fact.
- Daily closes; costs in the backtest are assumed. Nine early-2023 events have no funding history and are left out of the net result.
- The sizing in the table is mechanical: it ignores the path inside a week, see the column `adverse` in `trades.csv`.
- Code and text were drafted with an AI assistant.

Not investment advice. No orders are sent.
