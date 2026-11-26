# Paper trading rules, v1

Frozen on 2026-11-25, before the first trade. The code is `unlocks/rules.py`; the tag is `rules-v1`.
Nothing here changes until 20 events are closed. Any change after that starts a new version and a new count.

## Hypothesis

A token loses more than BTC in the week before a cliff unlock of at least 10% of the supply unlocked so far.

## Event

- Source: DefiLlama emissions, non-circulating buckets excluded. The calendar is refreshed daily.
  `first_seen` and size changes are kept in `paper/calendar.json`, so later edits of the schedule are visible.
- Size: one-day step / everything unlocked before it, at least 10%, and at least 5x the median of the +-5 days around it.
- Only the largest cliff within +-14 days. The token has a Hyperliquid perp with 90+ daily candles, listed 45+ days before the unlock.
- Excluded majors: see `EXCLUDED` in the code.

## Trade

- Entry: first run after 00:00 UTC seven days before the unlock. More than 12 hours late = recorded as not traded.
- Short $1,000 of the token, long $1,000 of BTC. Fills walk the live order book; a thin book is penalised and flagged.
- Exit: first run after the unlock day starts (00:00 UTC, the first midnight at or after the unlock).
- Costs: 0.045% taker fee per fill, real book slippage, hourly funding on both legs.
- One position per token.

## Books

| Book | What it is |
|---|---|
| primary | Hedged, no stop, no filter. Replicates the backtest. **The only book used for the decision.** |
| naked | Short leg only. Shows what the hedge does. |
| tradable | Hedged, 25% stop on the token, skipped if shorts paid more than 4% in the previous 24h. Shows what real risk limits would have cost. |

The stop and the funding limit are risk limits, not optimisations. On history the 25% stop lowered the mean
from +6.3% to +5.1%, and funding above 3.9% a week never occurred.

## Decision after 20 closed events

Continue towards real money only if **all** hold for the primary book:

1. mean net result above zero, and the lower end of its 90% bootstrap interval above zero;
2. mean token-minus-BTC move below the mean control (same token, earlier ordinary weeks);
3. still positive without the two best trades.

Otherwise the idea is closed. Known limit: with a standard deviation near 12% per trade, 20 events can confirm
an effect of about +5% per trade or more, but not one the size of 2026 (+2.6%). A weak real effect would be rejected.
