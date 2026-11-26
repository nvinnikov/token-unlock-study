# Backtest results

786 cliff unlocks >= 1%, 68 tokens, 2023-03 to 2026-11.

## Token minus BTC, 7 days before the unlock

| Size | Events | Mean | Median | Fell | Minus control | 90% interval |
|---|---|---|---|---|---|---|
| 1-3% | 351 | -2.2% | -2.7% | 65% | -0.9% | -1.8% .. -0.1% |
| 3-10% | 340 | -2.3% | -3.3% | 64% | -1.3% | -2.7% .. +0.3% |
| >=10% | 95 | -7.6% | -9.1% | 80% | -5.6% | -7.9% .. -3.0% |

## Unlocks >= 10%, other windows (token minus BTC, days relative to the unlock)

| Window | Events | Mean | Minus control | 90% interval |
|---|---|---|---|---|
| -30 .. +0 | 95 | -15.2% | -6.6% | -10.8% .. -2.2% |
| -14 .. +0 | 95 | -7.9% | -4.7% | -8.0% .. -1.4% |
| -7 .. +0 | 95 | -7.6% | -5.6% | -8.0% .. -3.0% |
| +0 .. +1 | 95 | -1.8% | -1.7% | -2.6% .. -0.8% |
| +0 .. +7 | 95 | -1.5% | -0.2% | -2.9% .. +2.4% |
| +0 .. +14 | 95 | -3.4% | +0.4% | -3.0% .. +3.8% |

## Net result of unlocks >= 10% (funding and 0.4% costs included, % of the short notional)

| | Trades | Mean | Median | Wins | Std | Worst | 90% interval |
|---|---|---|---|---|---|---|---|
| hedged with BTC | 86 | +6.3% | +8.3% | 78% | +11.8% | -37.8% | +3.7% .. +8.7% |
| short only | 86 | +6.1% | +7.4% | 76% | +13.6% | -39.9% | +3.3% .. +8.8% |
| hedged, 25% stop | 86 | +5.1% | +8.0% | 74% | +13.1% | -27.2% | +2.3% .. +7.8% |

Hedged, by year:

| | Trades | Mean | Median | Wins | Std | Worst | 90% interval |
|---|---|---|---|---|---|---|---|
| 2023 | 11 | +2.4% | +5.0% | 64% | +12.5% | -24.6% | -3.5% .. +9.0% |
| 2024 | 32 | +7.4% | +11.5% | 84% | +12.9% | -37.8% | +2.1% .. +12.1% |
| 2025 | 28 | +8.6% | +10.6% | 82% | +9.7% | -18.6% | +5.3% .. +11.4% |
| 2026 | 15 | +2.6% | +3.6% | 67% | +10.9% | -22.0% | -1.8% .. +7.4% |

Mean token funding over the week: -0.24% (worst -3.9%).

Hedged mean without the five best trades: +5.3%.

## Funding paid or received by the short over the week

| Funding | Trades | Net, hedged |
|---|---|---|
| received | 44 | +3.2% |
| paid up to 0.5% | 20 | +7.8% |
| paid 0.5-2% | 17 | +12.1% |
| paid 2-5% | 5 | +7.7% |

## What the BTC leg does

| BTC over the week | Trades | Short only | Hedged |
|---|---|---|---|
| up more than 5% | 16 | -2.4% | +7.8% |
| up to +5% | 31 | +1.9% | +3.6% |
| down to -5% | 22 | +9.3% | +6.7% |
| down more than 5% | 17 | +17.6% | +9.4% |
