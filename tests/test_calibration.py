"""Calibration audit: the Brier score and its decomposition."""
import unittest

from support import load

audit_mod = load("skills/calibration-audit/scripts/calibration_audit.py")
audit = audit_mod.audit


class Brier(unittest.TestCase):
    def test_a_perfect_forecaster_scores_zero(self):
        self.assertEqual(audit([(1.0, 1), (0.0, 0), (1.0, 1)]).brier, 0.0)

    def test_a_reversed_forecaster_scores_one(self):
        self.assertEqual(audit([(1.0, 0), (0.0, 1)]).brier, 1.0)

    def test_a_coin_flip_forecast_scores_a_quarter(self):
        result = audit([(0.5, 1), (0.5, 0)])
        self.assertEqual(result.brier, 0.25)
        self.assertEqual(result.base_rate, 0.5)
        self.assertEqual(result.uncertainty, 0.25)


class Decomposition(unittest.TestCase):
    """Brier = reliability - resolution + uncertainty.

    The identity is exact only when every forecast inside a bin is the same
    value, so these cases use one distinct forecast per bin, which is also
    how a real audit of a discrete model tends to look.
    """

    def assert_decomposes(self, pairs):
        r = audit(pairs)
        self.assertAlmostEqual(r.brier, r.reliability - r.resolution + r.uncertainty, places=12)

    def test_holds_for_a_well_calibrated_set(self):
        pairs = [(0.15, 1)] + [(0.15, 0)] * 5 + [(0.85, 1)] * 5 + [(0.85, 0)]
        self.assert_decomposes(pairs)

    def test_holds_for_an_overconfident_set(self):
        pairs = [(0.95, 1)] * 6 + [(0.95, 0)] * 4 + [(0.05, 0)] * 8 + [(0.05, 1)] * 2
        self.assert_decomposes(pairs)

    def test_a_calibrated_forecaster_has_no_reliability_penalty(self):
        # Said 50% and half of them won; said 90% and nine in ten won.
        pairs = [(0.5, 1), (0.5, 0)] + [(0.9, 1)] * 9 + [(0.9, 0)]
        self.assertAlmostEqual(audit(pairs).reliability, 0.0, places=12)

    def test_a_forecaster_who_says_the_base_rate_has_no_resolution(self):
        pairs = [(0.5, 1)] * 5 + [(0.5, 0)] * 5
        self.assertAlmostEqual(audit(pairs).resolution, 0.0, places=12)


class Bins(unittest.TestCase):
    def test_a_forecast_of_one_lands_in_the_last_bin_not_off_the_end(self):
        result = audit([(1.0, 1), (0.0, 0)], n_bins=10)
        self.assertEqual([(b.lo, b.hi) for b in result.bins], [(0.0, 0.1), (0.9, 1.0)])

    def test_empty_bins_are_left_out(self):
        self.assertEqual(len(audit([(0.05, 1), (0.05, 0)], n_bins=10).bins), 1)

    def test_the_gap_is_what_happened_minus_what_was_said(self):
        # Said 20%, it happened half the time.
        bin_stats = audit([(0.2, 1), (0.2, 0)]).bins[0]
        self.assertAlmostEqual(bin_stats.gap, 0.3, places=12)
        self.assertEqual(bin_stats.n, 2)

    def test_bin_counts_add_up_to_the_sample(self):
        pairs = [(i / 100, i % 2) for i in range(1, 100)]
        result = audit(pairs)
        self.assertEqual(sum(b.n for b in result.bins), result.n)

    def test_no_data_is_an_error_not_a_zero(self):
        with self.assertRaises(ValueError):
            audit([])


if __name__ == "__main__":
    unittest.main()
