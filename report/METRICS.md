# Portfolio metrics of the unlock backtest

Rebuilt by `python3 -m report.metrics` from `backtest/trades.csv`. In-sample history, 86 trades, 2023-06-17 to 2026-10-02.

Sizing for this table: 10% of capital in the short and 10% in BTC per trade, both fully funded, no leverage, returns added, not compounded.

| Metric | Value |
|---|---|
| Mean per trade, % of the short leg | +6.3% |
| Std per trade | +11.9% |
| t-statistic, months as clusters | 4.0 |
| Sharpe of monthly portfolio returns, annualised | 1.96 |
| Months, of which without trades | 41, 3 |
| Sum of monthly returns, 41 months | +54.3% |
| Max drawdown, measured at exits | -5.4% |
| Beta of the hedged trade to BTC | -0.06 |
| Beta of the short leg alone to BTC | -1.04 |
| Trades a month | 2.1 |

## Stability

| Part | Trades | Mean | Wins |
|---|---|---|---|
| First half by date | 43 | +6.1% | 79% |
| Second half | 43 | +6.5% | 77% |
| Without the best five | 81 | +5.3% | 77% |
| Without the best five tokens | 69 | +4.7% | 74% |
| 2026 only | 15 | +2.6% | 67% |

## How much of this is search

Six windows and three size buckets were looked at. The best of 18 independent tests shows |t| of about 2.1 by luck, of 100 about 2.7. The t above is 4.0, but the tests were not independent and the window was chosen after looking.

Drawdown is measured at trade exits. The path inside a week is worse: see the worst daily close against the short in `backtest/trades.csv`, column `adverse`.
