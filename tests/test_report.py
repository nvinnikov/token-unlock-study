import pathlib
import unittest
import xml.dom.minidom

from report import figures, metrics


class Metrics(unittest.TestCase):
    def rows(self):
        return [{"unlock": "2024-01-10", "coin": "A", "hedged": .10, "btc": .0}, {"unlock": "2024-01-20", "coin": "A", "hedged": -.04, "btc": .1},
                {"unlock": "2024-03-05", "coin": "B", "hedged": .02, "btc": -.1}]

    def test_months_without_trades_are_zero(self):
        self.assertEqual([m for m, _ in metrics.monthly(self.rows(), weight=1)], ["2024-01", "2024-02", "2024-03"])
        self.assertAlmostEqual(dict(metrics.monthly(self.rows(), weight=1))["2024-01"], .06)

    def test_drawdown(self):
        self.assertAlmostEqual(metrics.max_drawdown([.1, -.05, -.02, .03]), .07)
        self.assertEqual(metrics.max_drawdown([.1, .1]), 0)

    def test_beta(self):
        self.assertAlmostEqual(metrics.beta([0, -2, 2], [0, 1, -1]), -2)

    def test_luck_grows_with_the_number_of_tries(self):
        self.assertLess(metrics.expected_best_t(1), metrics.expected_best_t(18))

    def test_clusters_matter(self):
        same = [{"unlock": f"2024-{m:02d}-01", "hedged": v} for m in (1, 2, 3, 4) for v in (.1 * m,) * 5]
        self.assertLess(metrics.clustered_t(same), 10)

    def test_published_numbers_follow_from_the_trades(self):
        t = metrics.trades()
        text = (pathlib.Path(metrics.ROOT) / "README.md").read_text()
        self.assertEqual(len(t), 86)
        self.assertIn(f"| {metrics.sharpe([v for _, v in metrics.monthly(t)]):.2f} |", text)
        self.assertIn(f"{100 * metrics.max_drawdown([v for _, v in metrics.monthly(t)]):.1f}%", text)
        self.assertIn(f"| {metrics.clustered_t(t):.1f} |", text)


class Figures(unittest.TestCase):
    def test_ticks_pass_through_zero(self):
        for lo, hi in ((-.105, .004), (0, .56), (-.3, .02)):
            t = figures.ticks(lo, hi)
            self.assertIn(0, t)
            self.assertTrue(t[0] <= lo and t[-1] >= hi)

    def test_saved_figures_are_valid(self):
        for name in ("event_path", "cumulative"):
            xml.dom.minidom.parse(str(figures.HERE / f"{name}.svg"))


if __name__ == "__main__":
    unittest.main()
