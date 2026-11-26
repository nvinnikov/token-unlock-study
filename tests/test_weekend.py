import io
import os
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta

from unittest import mock

from weekend.common import HOUR, UTC, boot, get_json, ms, us_close_hour
from weekend.world import study as world


class Common(unittest.TestCase):
    def test_close_hour_follows_new_york_clock(self):
        hours = {d: us_close_hour(datetime(*d, tzinfo=UTC)) for d in ((2026, 3, 6), (2026, 3, 9), (2026, 10, 30), (2026, 11, 2))}
        self.assertEqual(list(hours.values()), [21, 20, 20, 21])

    def test_boot_repeats_and_covers_the_mean(self):
        rows = [(i % 7, i / 10) for i in range(50)]
        self.assertEqual(boot(rows), boot(rows))
        lo, hi = boot(rows)
        self.assertTrue(lo < 2.45 < hi)


    def test_refused_request_is_not_an_empty_answer(self):
        refusal = urllib.error.HTTPError("u", 400, "bad", {}, io.BytesIO())
        with mock.patch("urllib.request.urlopen", side_effect=refusal):
            self.assertIsNone(get_json("http://x"))
            with self.assertRaises(urllib.error.HTTPError):
                get_json("http://x", missing=())


class World(unittest.TestCase):
    FRI = datetime(2026, 11, 20, tzinfo=UTC)

    def at(self, hours):
        return ms(self.FRI + timedelta(hours=hours))

    def test_price_ignores_empty_candles(self):
        t = 100 * HOUR
        candles = {t: (99.0, 0.0), t - HOUR: (50.0, 900.0)}
        self.assertEqual(world.price(candles, "binance", t), 50.0)
        self.assertIsNone(world.price({t - 5 * HOUR: (50.0, 900.0)}, "binance", t))
        self.assertEqual(world.price({t - 5 * HOUR: (50.0, 900.0)}, "bybit-token", t), 50.0)

    def test_events_subtract_friday_basis_and_skip_holidays(self):
        prices = {("binance", "X"): {self.at(21): (101.0, 1e5), self.at(36): (103.0, 1e5)}}
        days = {"2026-11-20": (99, 100), "2026-11-23": (102, 104)}
        row, = world.events({"X": days}, prices)
        self.assertAlmostEqual(row["Sat 12"], .02)
        self.assertAlmostEqual(row["hold"], .02)
        self.assertIsNone(row["Sun 20"])
        self.assertEqual(world.events({"X": {"2026-11-20": (99, 100)}}, prices), [])

    def test_gap_enters_one_hour_later(self):
        rich = {self.at(21): 100, self.at(30): 102, self.at(31): 101.5, self.at(88): 100}
        fair = {t: 100 for t in rich}
        prices = {("binance", "X"): {t: (p, 1e5) for t, p in rich.items()}, ("okx", "X"): {t: (p, 1e5) for t, p in fair.items()}}
        e, = world.gap_events({"X": {"2026-11-20": (99, 100)}}, prices)
        self.assertAlmostEqual(e["pnl"], .015)
        self.assertEqual(e["pair"], ("binance", "okx"))


def candle(day, hour, p):
    return [f"{day} {hour:02d}:00:00", p, p, p, p, 1]


if __name__ == "__main__":
    unittest.main()
