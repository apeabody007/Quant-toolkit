"""P&L attribution: the confidence interval and the buckets trades are sliced
into."""
import unittest

from support import load

attr = load("skills/pnl-attribution/scripts/attribute.py")


class WilsonInterval(unittest.TestCase):
    def test_fifty_of_a_hundred_matches_the_published_interval(self):
        low, high = attr.wilson_ci(50, 100)
        self.assertAlmostEqual(low, 0.4038, places=4)
        self.assertAlmostEqual(high, 0.5962, places=4)

    def test_no_trades_is_the_whole_range_not_a_crash(self):
        self.assertEqual(attr.wilson_ci(0, 0), (0.0, 1.0))

    def test_a_clean_sweep_does_not_promise_certainty(self):
        low, high = attr.wilson_ci(10, 10)
        self.assertEqual(high, 1.0)
        self.assertLess(low, 1.0)
        self.assertGreater(low, 0.6)

    def test_no_wins_at_all_still_has_an_upper_bound(self):
        low, high = attr.wilson_ci(0, 10)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.2775, places=4)

    def test_more_trades_narrow_the_interval(self):
        narrow = attr.wilson_ci(500, 1000)
        wide = attr.wilson_ci(5, 10)
        self.assertLess(narrow[1] - narrow[0], wide[1] - wide[0])

    def test_the_interval_is_never_inverted(self):
        for n in (1, 3, 17, 250):
            for wins in range(n + 1):
                low, high = attr.wilson_ci(wins, n)
                self.assertLessEqual(low, high)
                self.assertGreaterEqual(low, 0.0)
                self.assertLessEqual(high, 1.0)


class Buckets(unittest.TestCase):
    def test_price_buckets_split_where_they_say_they_do(self):
        self.assertEqual(attr.price_bucket(0.29), "0-30c")
        self.assertEqual(attr.price_bucket(0.30), "30-50c")
        self.assertEqual(attr.price_bucket(0.49), "30-50c")
        self.assertEqual(attr.price_bucket(0.50), "50-70c")
        self.assertEqual(attr.price_bucket(0.69), "50-70c")
        self.assertEqual(attr.price_bucket(0.70), "70-100c")

    def test_edge_on_a_yes_is_forecast_over_fill(self):
        self.assertEqual(attr.edge_bucket(0.62, 0.48, "yes"), "10-20%")
        self.assertEqual(attr.edge_bucket(0.50, 0.48, "yes"), "0-5%")
        self.assertEqual(attr.edge_bucket(0.90, 0.40, "yes"), "20%+")

    def test_edge_on_a_no_is_measured_against_the_other_side(self):
        # Forecast 30% YES, buying NO at 0.60: the edge is 0.70 - 0.60.
        self.assertEqual(attr.edge_bucket(0.30, 0.60, "no"), "5-10%")

    def test_a_trade_with_no_edge_lands_in_the_bottom_bucket(self):
        self.assertEqual(attr.edge_bucket(0.48, 0.48, "yes"), "0-5%")
        self.assertEqual(attr.edge_bucket(0.40, 0.48, "yes"), "0-5%")


class Slices(unittest.TestCase):
    def trade(self, **kwargs):
        fields = dict(side="yes", fill_price=0.5, forecast_p=0.6, outcome=1,
                      cost=1.0, pnl=0.0, cohort="")
        fields.update(kwargs)
        return attr.Trade(**fields)

    def test_groups_are_summed_and_sorted_by_label(self):
        trades = [self.trade(cohort="b", cost=1.0, pnl=1.0),
                  self.trade(cohort="a", cost=2.0, pnl=-1.0),
                  self.trade(cohort="a", cost=2.0, pnl=3.0)]
        stats = attr.slice_by(trades, lambda t: t.cohort)
        self.assertEqual([s.label for s in stats], ["a", "b"])
        self.assertEqual(stats[0].n, 2)
        self.assertEqual(stats[0].pnl, 2.0)
        self.assertEqual(stats[0].cost, 4.0)

    def test_roi_is_profit_over_what_was_risked(self):
        trades = [self.trade(cost=10.0, pnl=2.0), self.trade(cost=10.0, pnl=-1.0)]
        self.assertAlmostEqual(attr.slice_by(trades, lambda t: "all")[0].roi, 0.05, places=12)

    def test_a_win_is_a_positive_pnl_not_a_settled_outcome(self):
        trades = [self.trade(pnl=0.5, outcome=0), self.trade(pnl=0.0, outcome=1)]
        stats = attr.slice_by(trades, lambda t: "all")[0]
        self.assertEqual(stats.wins, 1)
        self.assertEqual(stats.hit_rate, 0.5)

    def test_free_trades_do_not_divide_by_zero(self):
        stats = attr.slice_by([self.trade(cost=0.0, pnl=0.0)], lambda t: "all")[0]
        self.assertEqual(stats.roi, 0.0)


if __name__ == "__main__":
    unittest.main()
