# Weekend trading: buy on the exchange, sell while it is closed

One study on US stocks and the crypto venues that trade them around the clock.

| | Venue | Verdict on 2026-11-25 | Note | Tables |
|---|---|---|---|---|
| World | US stocks, seven crypto venues | No | [world/RESEARCH.md](world/RESEARCH.md) | [world/RESULTS.md](world/RESULTS.md) |

## Run

Standard library only, Python 3.9+. Raw data goes to `data/raw/weekend`, which is not committed.

```bash
python3 -m weekend.world.fetch      # about 20 minutes
python3 -m weekend.world.study
```
