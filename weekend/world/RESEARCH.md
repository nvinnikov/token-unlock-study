# World: buy US stocks on Friday, sell off-exchange at the weekend

As of 2026-11-25. All tables: [RESULTS.md](RESULTS.md).

## In short

- **No.** Selling on Sunday brought +0.28% before costs over 64 weekends. Waiting for the Monday open brought +0.53%.
- **Saturday is flat** on every venue: -0.09% to +0.01% at 12:00 UTC.
- **No stock stands out reliably.** NVDA, TSLA, GOOGL and RKLB rose by Sunday in 67-79% of weekends, and each was higher still on Monday.
  AAPL was above its Friday close on 41% of Sundays.
- **Differences between venues used to pay and stopped.** February to June 2026: +0.5-0.6% per event before costs. Since July: +0.1-0.2%, below costs.

## Question

Shares bought at the Friday close cannot be sold on a crypto venue. The sale is a token or a perpetual contract on the same share,
or the whole trade is done in that contract. If the weekend price is systematically above the Friday close, the trade pays.

## Data

- 40 US stocks and ETFs, hourly, July 2025 to 20 November 2026. History differs by venue: tokens on Bybit from July 2025, perpetuals on Binance, OKX and Bybit from 2026.
- Venues: Binance, OKX, Bybit and Bitget perpetuals, Bybit and Gate tokens, Hyperliquid (last 5,000 hours only).
- Entry is the official Friday close, exit on Monday is the official open. Weekends next to an exchange holiday are left out.
- The Friday difference between venue and exchange is subtracted: venues quote in USDT, about 0.1% above the official price.
- A candle counts only if money changed hands in it.

## Findings

**Sunday is part of the rise to Monday, not a premium.** Every period except February to April 2026 rose by Sunday, and the Monday open was higher than Sunday in all periods but May to August 2026.
Mondays were unusually strong in this sample. Checked separately, not rebuilt by this code: Nasdaq-100 from Friday close to Monday close
averaged -0.01% (1986-2005), -0.02% (2006-2015), +0.10% (2016 to September 2025) and +0.56% since October 2025.

**Stocks.** 7 of 35 have t of 2 or more, about 2 expected by chance. They move together, so this is closer to one observation than to seven.
GME is the only one that rose by Sunday and fell by Monday: best of 35, and +0.28% in the second half of its history.

**Venue gaps.** Two perpetuals on one stock differ by 0.5% or more; enter an hour later, close on Monday about an hour and a half after the open.
The result does not depend on market direction. 120 events, 28 weekends. The median gross result fell from +0.58% to +0.04%.
Costs of four trades are assumed at 0.3%. A likely reason is more arbitrage; the data cannot show it.

## Weak points

- One market year. The May to August 2026 weekends carry much of the average.
- Spreads at the weekend are not measured; results are trade prices.
- The stock list is today's popular names.
- Several exit hours and venues were compared, so the best cells are partly selection.
- Lang & Schwarz in Germany trades shares on Saturday and Sunday ([hours](https://www.ls-tc.de/en/tradingtimes)); no open price history was found.
