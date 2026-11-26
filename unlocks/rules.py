"""Frozen trading rules, v1. See RULES.md. Do not edit before the 20-event evaluation."""
from datetime import datetime, timezone

DAY = 86400
VERSION = "v1"
START = int(datetime(2026, 11, 25, tzinfo=timezone.utc).timestamp())

MIN_FRACTION = 0.10        # unlock size / previously unlocked supply
CANDIDATE_FRACTION = 0.01  # cliffs considered when looking for a bigger neighbour
NEIGHBOUR_DAYS = 14        # keep only the largest cliff within +-14 days
CLIFF_VS_MEDIAN = 5        # daily step must be >= 5x the median of +-5 days
MIN_HISTORY_DAYS = 90      # daily candles required
MIN_LISTED_BEFORE = 45     # days between listing and the unlock

HOLD_DAYS = 7              # enter 7 days before, exit at the unlock
ENTRY_WINDOW = 12 * 3600   # a later entry is recorded as missed

NOTIONAL = 1000.0          # USD per leg
TAKER_FEE = 0.00045        # Hyperliquid base taker fee
STOP_RISE = 0.25           # 'tradable' book only
STOP_SLIPPAGE = 0.005
MAX_FUNDING_24H = -0.04    # 'tradable' book: skip if shorts paid > 4% in the last 24h
EVALUATE_AT = 20           # closed events

# Majors are excluded: they were excluded from the backtest universe.
EXCLUDED = {"BTC", "ETH", "SOL", "BNB", "LTC", "DOGE", "BCH", "ETC", "XMR", "ZEC"}
