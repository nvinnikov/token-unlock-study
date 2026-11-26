import json
import unittest

from unlocks import paper as P
from unlocks import rules as R
from unlocks.detect import cliffs, map_symbols

T0 = R.START + 100 * R.DAY


def doc(steps, label="Team", categories=None):
    """steps: {day: amount}; builds a cumulative DefiLlama-like document."""
    cum, rows = 0, []
    for d in range(0, 200):
        cum += steps.get(d, 0)
        rows.append({"timestamp": T0 + d * R.DAY, "unlocked": cum})
    return {"documentedData": {"data": [{"label": label, "data": rows}]}, "categories": categories or {"insiders": ["Team"]}}


class Detect(unittest.TestCase):
    def test_cliff_size_and_insiders(self):
        c = cliffs(doc({0: 1000, 100: 200}))
        self.assertEqual([(x["t"], round(x["fraction"], 3), x["insiders"]) for x in c], [(T0 + 100 * R.DAY, 0.2, 1.0)])

    def test_linear_emission_is_not_a_cliff(self):
        steps = {d: 20 for d in range(1, 200)}
        steps[0] = 1000
        self.assertEqual(cliffs(doc(steps)), [])

    def test_only_largest_neighbour_kept(self):
        c = cliffs(doc({0: 1000, 100: 150, 108: 300}))
        self.assertEqual([x["t"] for x in c], [T0 + 108 * R.DAY])

    def test_noncirculating_ignored(self):
        self.assertEqual(cliffs(doc({0: 1000, 100: 500}, categories={"noncirculating": ["Team"]})), [])

    def test_mapping(self):
        idx = [{"protocolSlug": "a", "name": "A", "tokenPrice": [{"symbol": "bonk"}]},
               {"protocolSlug": "b", "name": "B", "tokenPrice": [{"symbol": "BTC"}]},
               {"protocolSlug": "c", "name": "C", "tokenPrice": []}]
        self.assertEqual(map_symbols(idx, {"kBONK", "BTC"}), {"kBONK": {"slug": "a", "name": "A"}})


class Math(unittest.TestCase):
    def test_fill_walks_the_book(self):
        px, q, ok = P.fill([(10, 50), (9, 100)], usd=1000)
        self.assertTrue(ok)
        self.assertAlmostEqual(px * q, 1000)
        self.assertAlmostEqual(q, 50 + 500 / 9)

    def test_thin_book_is_flagged_and_penalised(self):
        px, q, ok = P.fill([(10, 1), (9, 1)], usd=1000)
        self.assertFalse(ok)
        self.assertLess(px, 9)
        px, _, ok = P.fill([(10, 1), (11, 1)], qty=100)
        self.assertFalse(ok)
        self.assertGreater(px, 11)

    def pos(self):
        return {"qty": 100, "entry_px": 10, "btc_qty": 0.01, "btc_entry_px": 100000}

    def test_short_gains_when_token_falls(self):
        r = P.pnl(self.pos(), 9, 100000, 0, 0)
        self.assertAlmostEqual(r["token"], 100)
        self.assertAlmostEqual(r["net"], 100 - R.TAKER_FEE * (1900 + 2000), places=5)

    def test_hedge_cancels_market_move(self):
        r = P.pnl(self.pos(), 11, 110000, 0, 0)
        self.assertAlmostEqual(r["token"] + r["btc"], 0)

    def test_negative_funding_is_paid_by_the_short(self):
        h = 3600000
        f = P.funding_usd([(h, -0.001), (2 * h, -0.001), (3 * h, -0.5)], {h: 10, 2 * h: 10}, 100, 0, 2 * h)
        self.assertAlmostEqual(f, -2.0)
        self.assertAlmostEqual(P.pnl(self.pos(), 10, 100000, f, 0)["funding_token"], -2.0)

    def test_positive_btc_funding_is_paid_by_the_long(self):
        self.assertAlmostEqual(P.pnl(self.pos(), 10, 100000, 0, 3)["funding_btc"], -3)

    def test_missing_price_fails_loudly(self):
        with self.assertRaises(ValueError):
            P.funding_usd([(3600000, 0.1)], {}, 1, 0, 3600000)

    def test_stop(self):
        c = [{"t": 0, "o": 10, "h": 99, "c": 10}, {"t": 900000, "o": 10, "h": 12, "c": 11}, {"t": 1800000, "o": 13, "h": 14, "c": 13}]
        self.assertEqual(P.find_stop(c, 1, 10**9, 12.5), (2700000, 13 * 1.005))  # gap: filled at the open
        self.assertIsNone(P.find_stop(c, 1, 10**9, 15))


class FakeApi:
    """Token at 10, BTC at 100; token price and funding can be changed by the test."""
    def __init__(self, unlock_t, now, rate=0.0):
        self.unlock_t, self.now, self.rate, self.px, self.extra = unlock_t, now, rate, 10.0, {}

    def perps(self):
        return {"AAA", "BTC"}

    def index(self):
        return [{"protocolSlug": "aaa", "name": "AAA", "tokenPrice": [{"symbol": "AAA"}]}]

    def schedule(self, slug):
        t = self.unlock_t
        rows = [{"timestamp": t + d * R.DAY, "unlocked": 1000 if d < 0 else 1500} for d in range(-60, 60)]
        return {"documentedData": {"data": [{"label": "Team", "data": rows}]}, "categories": {"insiders": ["Team"]}}

    def book(self, coin):
        p = self.px if coin == "AAA" else 100.0
        return [(p * 0.999, 1e9)], [(p * 1.001, 1e9)]

    def candles(self, coin, interval, start, end):
        step = {"1d": 86400000, "1h": 3600000, "15m": 900000}[interval]
        p = self.px if coin == "AAA" else 100.0
        return [{"t": t, "o": p, "h": self.extra.get("high", p) if coin == "AAA" else p, "c": p}
                for t in range(start // step * step, end, step)]

    def funding(self, coin, start, end):
        r = self.rate if coin == "AAA" else 0.0
        return [(t, r) for t in range((start // 3600000 + 1) * 3600000, end + 1, 3600000)]


class Flow(unittest.TestCase):
    def setUp(self):
        self.t = R.START + 30 * R.DAY
        self.entry = self.t - 7 * R.DAY
        P_docs = P.refresh_calendar.__globals__
        self._orig = P_docs["map_symbols"]
        # the sanity floor on fetched schedules needs >= 50 protocols
        P_docs["map_symbols"] = lambda idx, perps: dict({"AAA": {"slug": "aaa", "name": "AAA"}},
                                                        **{f"X{i}": {"slug": f"x{i}", "name": "x"} for i in range(60)})

    def tearDown(self):
        P.refresh_calendar.__globals__["map_symbols"] = self._orig

    def api(self, **kw):
        a = FakeApi(self.t, self.entry, **kw)
        base = a.schedule
        a.schedule = lambda slug: base(slug) if slug == "aaa" else {"documentedData": {"data": []}}
        return a

    def test_full_cycle_and_idempotency(self):
        api, cal, pos = self.api(rate=-0.0001), {"events": {}}, []
        P.step(api, cal, pos, self.entry - 3 * R.DAY)
        self.assertEqual(pos, [])
        P.step(api, cal, pos, self.entry + 600)
        self.assertEqual([p["status"] for p in pos], ["open"])
        self.assertIsNone(pos[0]["tradable_skipped"])
        P.step(api, cal, pos, self.entry + 3600)
        self.assertEqual(len(pos), 1)
        api.px = 8.0
        P.step(api, cal, pos, self.t + 300)
        b = pos[0]["books"]
        self.assertEqual(pos[0]["status"], "closed")
        self.assertGreater(b["primary"]["token"], 190)
        self.assertLess(b["primary"]["funding_token"], 0)
        self.assertEqual(b["tradable"], b["primary"])
        self.assertIsNotNone(pos[0]["control"])
        json.dumps(pos)
        self.assertIn("AAA", P.report(cal, pos, self.t + 300))
        P.step(api, cal, pos, self.t + 4000)
        self.assertEqual(len(pos), 1)

    def test_stop_only_affects_tradable(self):
        api, cal, pos = self.api(), {"events": {}}, []
        P.step(api, cal, pos, self.entry + 600)
        api.extra["high"] = 13.0
        P.step(api, cal, pos, self.t + 300)
        b = pos[0]["books"]
        self.assertLess(b["tradable"]["net_pct"], -0.2)
        self.assertIn("stopped", b["tradable"])
        self.assertGreater(b["primary"]["net_pct"], -0.02)

    def test_extreme_funding_skips_tradable_only(self):
        api, cal, pos = self.api(rate=-0.005), {"events": {}}, []
        P.step(api, cal, pos, self.entry + 600)
        self.assertEqual(pos[0]["tradable_skipped"], "funding")
        P.step(api, cal, pos, self.t + 300)
        self.assertIsNone(pos[0]["books"]["tradable"])
        self.assertIn("skipped", P.report(cal, pos, self.t + 300))

    def test_late_run_is_recorded_as_missed(self):
        api, cal, pos = self.api(), {"events": {}}, []
        P.step(api, cal, pos, self.entry - R.DAY)
        P.step(api, cal, pos, self.entry + 13 * 3600)
        self.assertEqual((pos[0]["status"], pos[0]["reason"]), ("not traded", "no run inside the entry window"))

    def test_dropped_event_is_not_traded(self):
        api, cal, pos = self.api(), {"events": {}}, []
        P.step(api, cal, pos, self.entry - 2 * R.DAY)
        api.schedule = lambda slug: {"documentedData": {"data": []}}
        P.step(api, cal, pos, self.entry + 600)
        self.assertEqual(pos, [])
        self.assertTrue(list(cal["events"].values())[0]["dropped_at"])

    def test_broken_upstream_is_reported_and_does_not_block_exit(self):
        api, cal, pos = self.api(), {"events": {}}, []
        P.step(api, cal, pos, self.entry + 600)
        api.schedule = lambda slug: None
        P.step(api, cal, pos, self.t + 300)
        self.assertEqual(pos[0]["status"], "closed")
        self.assertIn("only 0 schedules", cal["refresh_error"])

    def test_entry_uses_last_calendar_when_refresh_fails(self):
        api, cal, pos = self.api(), {"events": {}}, []
        P.step(api, cal, pos, self.entry - 2 * R.DAY)
        api.schedule = lambda slug: None
        P.step(api, cal, pos, self.entry + 600)
        self.assertEqual(pos[0]["status"], "open")


if __name__ == "__main__":
    unittest.main()
