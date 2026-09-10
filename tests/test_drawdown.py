"""Drawdown monitor: the high-water mark, the depth below it, and the verdict
that decides whether you keep trading."""
import unittest
from datetime import datetime, timedelta

from support import load

dd = load("skills/drawdown-monitor/scripts/drawdown.py")

START = datetime(2026, 9, 1, 12, 0)


def ledger(*pnls):
    """A trade a day, in order, starting 2026-09-01."""
    return [(START + timedelta(days=i), pnl) for i, pnl in enumerate(pnls)]


def status(*pnls, bankroll=1000.0, **kwargs):
    return dd.compute_status(ledger(*pnls), bankroll, dd.Thresholds(), **kwargs)


class HighWaterMark(unittest.TestCase):
    def test_an_empty_ledger_is_the_starting_bankroll(self):
        result = dd.compute_status([], 1000.0, dd.Thresholds())
        self.assertEqual(result.current_bankroll, 1000.0)
        self.assertEqual(result.hwm, 1000.0)
        self.assertEqual(result.current_dd, 0.0)
        self.assertEqual(result.level, "clear")

    def test_the_mark_follows_the_peak_not_the_last_trade(self):
        result = status(100, -50)
        self.assertEqual(result.hwm, 1100.0)
        self.assertEqual(result.current_bankroll, 1050.0)

    def test_the_mark_never_starts_below_the_opening_bankroll(self):
        self.assertEqual(status(-100).hwm, 1000.0)

    def test_a_new_peak_clears_the_drawdown_clock(self):
        result = status(100, -50, 200)
        self.assertIsNone(result.dd_since)
        self.assertEqual(result.dd_duration_days, 0)

    def test_the_clock_starts_at_the_first_trade_below_the_peak(self):
        result = status(100, -50, -10, -10)
        self.assertEqual(result.dd_since, START + timedelta(days=1))
        self.assertEqual(result.dd_duration_days, 2)


class Verdict(unittest.TestCase):
    def test_a_shallow_dip_is_clear(self):
        self.assertEqual(status(-40).level, "clear")

    def test_five_percent_down_is_a_warning(self):
        result = status(-50)
        self.assertAlmostEqual(result.current_dd, 0.05, places=12)
        self.assertEqual(result.level, "warn")

    def test_ten_percent_down_is_derisk(self):
        self.assertEqual(status(-100).level, "derisk")

    def test_twenty_percent_down_is_a_halt(self):
        self.assertEqual(status(-200).level, "halt")

    def test_the_depth_is_measured_against_the_peak_not_the_start(self):
        # Up to 1200, back to 1000: flat on the month, 16.7% off the peak.
        result = status(200, -200)
        self.assertAlmostEqual(result.current_dd, 200 / 1200, places=12)
        self.assertEqual(result.level, "derisk")


class HighWaterWindow(unittest.TestCase):
    def test_an_old_peak_falls_out_of_the_window(self):
        # A peak on day 0, then a long grind down. The window does not rewind
        # the bankroll, it only decides which trades may set the mark, so the
        # windowed mark is the best balance seen inside the window: 1400 on
        # day 5, not the 1500 peak on day 0.
        trades = ledger(500, *([-20] * 10))
        windowed = dd.compute_status(trades, 1000.0, dd.Thresholds(), hwm_window_days=5)
        all_time = dd.compute_status(trades, 1000.0, dd.Thresholds())
        self.assertEqual(all_time.hwm, 1500.0)
        self.assertEqual(windowed.hwm, 1400.0)
        self.assertLess(windowed.current_dd, all_time.current_dd)

    def test_a_window_wide_enough_to_hold_the_peak_matches_all_time(self):
        trades = ledger(500, *([-20] * 10))
        windowed = dd.compute_status(trades, 1000.0, dd.Thresholds(), hwm_window_days=30)
        all_time = dd.compute_status(trades, 1000.0, dd.Thresholds())
        self.assertEqual(windowed.hwm, all_time.hwm)
        self.assertEqual(windowed.current_dd, all_time.current_dd)


if __name__ == "__main__":
    unittest.main()
