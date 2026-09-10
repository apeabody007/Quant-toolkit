"""Kelly sizing: the fraction itself, then the guardrails around it."""
import unittest

from support import load

kelly = load("skills/kelly-sizer/scripts/kelly.py")


class KellyFraction(unittest.TestCase):
    def test_yes_edge_is_edge_over_downside(self):
        # 62c fair value on a 48c contract: (0.62 - 0.48) / (1 - 0.48)
        self.assertAlmostEqual(kelly.kelly_fraction(0.62, 0.48), 0.2692307, places=6)

    def test_no_edge_means_no_bet(self):
        self.assertEqual(kelly.kelly_fraction(0.48, 0.48), 0.0)

    def test_negative_edge_is_negative(self):
        self.assertLess(kelly.kelly_fraction(0.40, 0.48), 0)

    def test_no_side_is_the_mirror_of_yes(self):
        # Betting NO at price P with belief p is betting YES at 1-P with 1-p.
        for p, price in [(0.30, 0.52), (0.62, 0.48), (0.05, 0.91)]:
            self.assertAlmostEqual(
                kelly.kelly_fraction(p, price, "no"),
                kelly.kelly_fraction(1 - p, 1 - price, "yes"),
                places=12,
            )

    def test_certainty_stakes_everything(self):
        self.assertEqual(kelly.kelly_fraction(1.0, 0.5), 1.0)

    def test_rejects_prices_off_the_board(self):
        for price in (0.0, 1.0, -0.1, 1.5):
            with self.assertRaises(ValueError):
                kelly.kelly_fraction(0.5, price)

    def test_rejects_probabilities_off_the_board(self):
        for p in (-0.01, 1.01):
            with self.assertRaises(ValueError):
                kelly.kelly_fraction(p, 0.5)

    def test_rejects_an_unknown_side(self):
        with self.assertRaises(ValueError):
            kelly.kelly_fraction(0.5, 0.4, "maybe")


class SizePosition(unittest.TestCase):
    def test_the_haircut_shrinks_the_bet(self):
        result = kelly.size_position(0.62, 0.48, 1000, edge_discount=0.02,
                                     multiplier=1.0, per_trade_cap_pct=1.0)
        self.assertLess(result.discounted_fraction, result.raw_fraction)

    def test_the_multiplier_is_applied_after_the_haircut(self):
        result = kelly.size_position(0.62, 0.48, 1000, multiplier=0.25,
                                     per_trade_cap_pct=1.0)
        self.assertAlmostEqual(result.fractional_kelly,
                               result.discounted_fraction * 0.25, places=12)

    def test_a_big_edge_is_held_to_the_per_trade_cap(self):
        result = kelly.size_position(0.90, 0.40, 1000, per_trade_cap_pct=0.02)
        self.assertEqual(result.final_fraction, 0.02)
        self.assertEqual(result.binding_cap, "per-trade cap")

    def test_open_positions_eat_the_headroom(self):
        # 30% cap with 29% already at risk leaves 1% of the bankroll.
        result = kelly.size_position(0.90, 0.40, 1000, per_trade_cap_pct=1.0,
                                     total_exposure_cap_pct=0.30,
                                     current_exposure=290)
        self.assertAlmostEqual(result.final_fraction, 0.01, places=12)
        self.assertEqual(result.binding_cap, "total-exposure cap")

    def test_no_headroom_means_no_trade(self):
        result = kelly.size_position(0.90, 0.40, 1000, total_exposure_cap_pct=0.30,
                                     current_exposure=400)
        self.assertEqual(result.final_fraction, 0.0)
        self.assertEqual(result.contract_count, 0)
        self.assertEqual(result.dollar_stake, 0.0)

    def test_no_edge_buys_nothing(self):
        result = kelly.size_position(0.40, 0.48, 1000)
        self.assertEqual(result.discounted_fraction, 0.0)
        self.assertEqual(result.contract_count, 0)
        self.assertEqual(result.dollar_stake, 0.0)

    def test_the_stake_is_whole_contracts_at_the_contract_price(self):
        result = kelly.size_position(0.90, 0.40, 1000, per_trade_cap_pct=0.02)
        self.assertEqual(result.contract_count, int(20 / 0.40))
        self.assertAlmostEqual(result.dollar_stake, result.contract_count * 0.40, places=2)

    def test_a_no_bet_pays_the_no_price(self):
        result = kelly.size_position(0.10, 0.60, 1000, side="no", per_trade_cap_pct=0.02)
        self.assertEqual(result.contract_count, int(20 / 0.40))


if __name__ == "__main__":
    unittest.main()
