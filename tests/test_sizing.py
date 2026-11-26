import unittest
from datetime import datetime

from backtest import sizing as Z

BOOK = [[(99.0, 10), (98.0, 10)], [(101.0, 10), (102.0, 10)]]  # bids, asks


class Slippage(unittest.TestCase):
    def test_fill_walks_the_book(self):
        self.assertEqual(Z.fill(BOOK[1], 1010), 101.0)
        self.assertAlmostEqual(Z.fill(BOOK[1], 2030), 101.5, places=1)

    def test_fill_reports_missing_depth(self):
        self.assertIsNone(Z.fill(BOOK[0], 5000))

    def test_round_trip_is_sell_plus_buy_against_mid(self):
        self.assertAlmostEqual(Z.round_trip([BOOK], 500), 0.02)

    def test_round_trip_falls_back_to_a_coarser_book(self):
        deep = [[(98.0, 1000)], [(102.0, 1000)]]
        self.assertAlmostEqual(Z.round_trip([BOOK, deep], 50000), 0.04)
        self.assertIsNone(Z.round_trip([BOOK], 50000))

    def test_missing_depth_is_the_worst_outcome_not_dropped(self):
        self.assertEqual(Z.quantile([0.01, None, None], 0.5), float("inf"))
        self.assertEqual(Z.quantile([0.01, 0.02, None], 0.5), 0.02)


class Capital(unittest.TestCase):
    def test_curve(self):
        total, dd = Z.curve([0.10, -0.20], 0.5)
        self.assertAlmostEqual(total, 1.05 * 0.9 - 1)
        self.assertAlmostEqual(dd, -0.10)

    def test_concurrent_positions(self):
        d = lambda n: datetime(2026, 1, n)
        self.assertEqual(Z.concurrent([d(10)]), 1)
        self.assertEqual(Z.concurrent([d(10), d(17)]), 1)
        self.assertEqual(Z.concurrent([d(10), d(12), d(14)]), 3)


if __name__ == "__main__":
    unittest.main()
