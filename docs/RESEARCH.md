# Shorting tokens before large unlocks: research note

> **Under review (2026-11-29).** "Funding is not the problem" rests on a worst week of -3.9%. The first paper trade, BIGTIME, had shorts paying 9.2% in the 24 hours before entry. One event, so the backtest finding stands until closed paper events settle it. See [CLAIMS.md](../CLAIMS.md) C6.

As of 2026-11-25. All tables: [backtest/RESULTS.md](../backtest/RESULTS.md). Every trade: [backtest/trades.csv](../backtest/trades.csv).
Trade size: [backtest/SIZING.md](../backtest/SIZING.md).
Paper trading rules: [RULES.md](../RULES.md), live log: [paper/REPORT.md](../paper/REPORT.md).

## In short

- **Small unlocks do not work.** Below 10% of the unlocked supply, the effect is close to a control or inside the noise.
- **Large ones did, on history.** 10% and above: the token lost 7.6% against BTC in the last week, 5.6% more than on random dates.
- **Net of funding and costs: +6.3% per trade**, 78% winners, 86 trades. The percentage is of the short leg;
  with both legs fully funded and no leverage it is about 3.1% of capital.
- **2026 is weak:** 15 trades, +2.6%, 90% interval -1.8% to +7.4%. The effect may be fading.
- **No real money.** The effect was found and measured on the same data. Paper trading on new events is the test.

## Idea

Large holders receive tokens on a date known in advance. If they sell or hedge, the token should weaken before that date.
The trade: short the token 7 days before, long BTC for the same amount, close at the unlock.

## What was known before

| Source | Finding | Caveat |
|---|---|---|
| [Tokenomist, 846 unlocks](https://insights.unlocks.app/what-the-market-does-around-a-token-unlock/) | Shorts pay funding on 44% of the biggest unlock days, 24% on ordinary days | No price returns; sells unlock data |
| [Tokenomist, 236 unlocks](https://tokenomist.ai/learn/glossary-term/unlock-price-impact) | -14.7% median in the month before. Against matched peers: established tokens -2.6% (not significant), new ones -16% | Says it cannot settle whether a tradable edge survives costs |
| [Streamflow, citing Keyrock, 16,000+](https://streamflow.finance/blog/token-unlock-report) | About 90% of unlocks see price pressure, from 30 days before | Second-hand: the Keyrock page was not read |
| [6th Man Ventures, 2023](https://6thman.ventures/writing/token-unlocks) | No sustained impact in a 5,000+ sample | No BTC adjustment, no control group; a venture firm |

None of these tests a short with funding and trading costs.

## Method

- **Events:** DefiLlama emissions, mapped to Hyperliquid perps. One-day step of at least 1% of everything unlocked before it and at least
  5x the neighbouring days. The largest within 14 days is kept. Non-circulating buckets are excluded. 786 events, 68 tokens.
- **Prices and funding:** Hyperliquid daily closes and hourly funding.
- **Control:** the same token on 60 random dates within half a year, excluding 30 days around the event.
  Altcoins fall against BTC anyway, so the raw number overstates the effect.
- **Intervals:** bootstrap by calendar month, because unlocks cluster in time.
- **Costs:** 0.4% per round trip of both legs, assumed. Perps are used, so there is no token borrow; funding replaces it.
- **Unlock day:** the first 00:00 UTC at or after the unlock, so the window can include up to a day after it.

## Findings

**Size matters.** 1-3%: -0.9% minus control. 3-10%: -1.3%, inside the noise. 10%+: -5.6%.

**It happens before, not after.** For 10%+ the last week and the day after the unlock differ from control; the following two weeks do not.

**Funding is not the problem.** Mean -0.24% over the week, worst -3.9%. Shorts received funding in 44 of 86 trades.
Trades where the short paid more did better, not worse, so skipping expensive funding is not supported by this sample.

**The hedge smooths, it does not add.** Short only +6.1%, hedged +6.3%. When BTC rose more than 5%: -2.4% against +7.8%.
When BTC fell more than 5%: +17.6% against +9.4%. It does not help with a spike in the token itself.

**The tail is the risk.** Worst hedged trades: -38%, -25%, -24%. A 25% stop cuts the worst to -27% and the mean to +5.1%.

## Trade size

The backtest is in percent, so size does not enter it. Profit in dollars is `size x (edge - fees - slippage)`:
the edge stays the same, slippage grows with size. Slippage is measured on live Hyperliquid books, market orders, entry plus exit,
for 39 backtest tokens that still trade. Full tables: [backtest/SIZING.md](../backtest/SIZING.md).

| Short | Slippage, median token | Net, 2023-2026 | Net, as in 2026 |
|---|---|---|---|
| $1,000 | 0.13% | +6.4% = $64 | +2.7% = $27 |
| $5,000 | 0.23% | +6.3% = $315 | +2.6% = $129 |
| $10,000 | 0.31% | +6.2% = $622 | +2.5% = $250 |
| $25,000 | 0.52% | +6.0% = $1,500 | +2.3% = $570 |
| $50,000 | 0.85% | +5.7% = $2,835 | +1.9% = $974 |
| $100,000 | 1.63% | +4.9% = $4,886 | +1.2% = $1,163 |

- **Up to about $10,000 profit is nearly proportional to size.** The 0.4% cost in the backtest corresponds to roughly $5,000.
- **Above that it depends on the token.** In the worse quarter of tokens $50,000 costs at least 4.6%, which is a loss if the edge
  is as small as in 2026. At $100,000 the visible book is too thin for 14 of 39 tokens. ONDO takes $100,000 for 0.28%.
- **Books move fast.** Two snapshots a few minutes apart gave 1.2% and 0.6% for $10,000 of BIGTIME. Check the book before the trade.
- **Liquid tokens were not worse on history:** net +5.0%, +4.2% and +9.6% for low, middle and high turnover. About 30 trades each, so this is weak evidence.

**How much to short.** A working rule, not tested: 10% of capital in the short and the same in BTC, but no more than 1% of the token's
daily turnover. The median turnover before entry was $1.09M, so about $11,000; for the thinnest tenth about $2,000.

| Short, share of capital | Per year, 2023-2026 | 2026 so far | Worst trade |
|---|---|---|---|
| 5% | +8.5% | +1.9% | -1.9% |
| 10% | +17.6% | +3.9% | -3.8% |
| 20% | +37.8% | +7.7% | -7.6% |
| 30% | +60.6% | +11.4% | -11.3% |

No leverage: the token closed as much as 43% above entry against the short, and up to 3 positions were open at once.
The yearly figures come from the sample the rules were picked on, so treat them as an upper bound rather than a forecast.
Paper trades use $1,000 per leg and do not test larger sizes.

## Weak points

1. **The schedule is today's version.** DefiLlama may have corrected dates and sizes afterwards. The paper trader records `first_seen` to measure this.
2. **Selection.** The 7-day window was chosen from six, and the 10% bucket is one of three. Fourteen days is also positive before costs.
3. **Size is a proxy.** The denominator is cumulative unlocked supply in DefiLlama, not true float. Some values look odd (2Z: 291%).
4. **Survivorship.** Only tokens with a schedule in DefiLlama today and a Hyperliquid perp.
5. **Daily closes.** Intraday spikes are worse than the table shows; slippage is assumed.
6. **Nine early events** have no funding history and are left out of the net result.
7. **Today's books.** Sizing uses one snapshot of current order books, not the books on the dates of past trades.
8. **Small sample.** 86 trades, 15 of them in 2026. Twenty paper trades cannot confirm an effect as small as 2026.

## Worth challenging

- Does the 10% effect survive with true circulating supply as the denominator?
- Is it a recipient effect? Insider-heavy unlocks and player rewards behave differently in theory; the sample is thin.
- Does an altcoin basket hedge better than BTC?
- Is 2026 decay from crowding, or a normal bad stretch?

## Reproduce

```bash
python3 -m unittest
python3 -m backtest.fetch    # about 160 MB
python3 -m backtest.study
python3 -m backtest.sizing --snapshot BIGTIME ONDO GRAM    # or without arguments: from the saved snapshot
```

A fresh download uses the current DefiLlama data, so numbers can shift slightly. Not investment advice.
