# Conclusions

Every conclusion stated in README or docs, and whether it still holds. Rules: [CLAUDE.md](CLAUDE.md#conclusions-keep-them-current).
Statuses: current, under review, superseded, retracted.

All backtest rows rest on: DefiLlama emissions as the database stands today, mapped to Hyperliquid perps; Hyperliquid daily closes and hourly funding; 0.4% assumed cost per round trip; 786 events, 68 tokens, 2023-2026. They are in-sample: the effect was found and measured on the same history, and the 7-day window was chosen after looking at six.

| ID | Conclusion | Stated in | Rests on | Status | Checked | Note |
|---|---|---|---|---|---|---|
| C1 | Unlocks below 10% of the unlocked supply do not work: 1-3% gives -0.9% against the control, 3-10% gives -1.3%, inside the noise | docs/RESEARCH.md | backtest; control = same token on 60 random dates | current | 2026-11-25 | Not re-run |
| C2 | Unlocks of 10% and more: the token lost 7.6% against BTC in the last week, 5.6% more than on random dates | docs/RESEARCH.md | backtest | current | 2026-11-25 | Not re-run |
| C3 | Hedged short before unlocks of 10% and more: +6.3% per trade net of funding and costs, 78% winners, 86 trades, month-clustered t 4.0 | README.md, docs/RESEARCH.md, backtest/RESULTS.md, report/METRICS.md | backtest | current | 2026-11-25 | Nine early-2023 events have no funding history and are left out |
| C4 | Sharpe 1.96 of monthly returns (10% of capital per short, no leverage), max drawdown -5.4% at exits, beta to BTC -0.06 (short alone -1.04) | README.md, report/METRICS.md | backtest | current | 2026-11-25 | Drawdown at exits ignores the path inside a week (column `adverse` in trades.csv) |
| C5 | 2026 alone: 15 trades, +2.6%, 90% interval -1.8% to +7.4%; the effect may be fading | README.md, docs/RESEARCH.md | backtest | current | 2026-11-25 | |
| C6 | Funding is not the problem: mean -0.24% over the week, worst -3.9%; trades where shorts paid more did better | docs/RESEARCH.md, RULES.md ("funding above 3.9% a week never occurred") | backtest, 86 trades | under review | 2026-11-29 | The first paper trade, BIGTIME (entry 2026-11-26), had shorts paying 9.2% in the 24 hours before entry, more than twice the worst week in the backtest. One event; settle on closed paper events. RULES.md stays frozen. |
| C7 | The hedge smooths, it does not add: short only +6.1%, hedged +6.3% | docs/RESEARCH.md | backtest | current | 2026-11-25 | |
| C8 | The tail is the risk: worst hedged trades -38%, -25%, -24%; a 25% stop cuts the worst to -27% and the mean to +5.1% | docs/RESEARCH.md, RULES.md | backtest | current | 2026-11-25 | |
| C9 | Slippage is nearly proportional to size up to about $10,000 (median 0.31% at $10,000) | README.md, docs/RESEARCH.md, backtest/SIZING.md | Hyperliquid books, one snapshot on 2026-11-25 08:56 UTC, 39 tokens | current | 2026-11-25 | One snapshot; two snapshots minutes apart gave 1.2% and 0.6% for $10,000 of BIGTIME |
| C10 | Twenty closed paper events can confirm an effect of about +5% per trade, not one the size of 2026 | RULES.md, README.md (project card) | standard deviation near 12% per trade | current | 2026-11-25 | |
| C11 | At the 2026 event rate, 20 closed paper events take 13 to 20 months: late 2027 to mid 2028 | README.md (project card) | backtest events in 2026 (15 in January to October, 4 after June); paper calendar on 2026-11-28 (3 events to 2027-02-22) | current | 2026-11-29 | Re-check when the calendar changes |
| C12 | Seven other ideas were tested and rejected, with the numbers in the table | docs/REJECTED.md | one test per row | current | 2026-11-25 | Rows marked * have their code outside this repository and cannot be re-run from it |
| C13 | Buying US stocks on Friday and selling on a 24/7 venue on Sunday does not pay: +0.28% against +0.53% for waiting until Monday, venue gaps below the 0.3% cost | weekend/README.md, weekend/world/RESEARCH.md, docs/REJECTED.md | 64 weekends, seven venues | current | 2026-11-25 | |
| C14 | The rules in RULES.md were frozen on 2026-11-25, before the first paper trade | README.md, RULES.md | commits and GitHub Actions runs of the private research repository, from 2026-11-25 08:30 UTC | current | 2026-11-29 | Publicly verifiable only from this repository's first commit, 2026-11-26 12:16 UTC. The first paper entry, BIGTIME at 2026-11-26 03:29 UTC, was made by the private repository's runner before that |
