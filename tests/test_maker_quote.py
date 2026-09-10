"""Maker quoting: one tick inside the touch, and the cases where you should
not quote at all."""
import unittest

from support import load

maker = load("skills/maker-pricing/scripts/maker_quote.py")


class YesSide(unittest.TestCase):
    def setUp(self):
        self.quote = maker.compute_maker_quote("yes", bid=0.42, ask=0.48)

    def test_sits_one_tick_inside_the_ask(self):
        self.assertAlmostEqual(self.quote.limit_price, 0.47, places=6)
        self.assertEqual(self.quote.reason, "ok")

    def test_breakeven_carries_the_adverse_selection_cost(self):
        # 0.47 paid plus the 0.02 default haircut.
        self.assertAlmostEqual(self.quote.breakeven_prob, 0.49, places=6)

    def test_requote_band_spans_the_touch(self):
        self.assertAlmostEqual(self.quote.requote_lower, 0.42, places=6)
        self.assertAlmostEqual(self.quote.requote_upper, 0.48, places=6)

    def test_fee_saved_is_the_taker_maker_difference(self):
        quote = maker.compute_maker_quote("yes", 0.42, 0.48, taker_fee=0.07, maker_fee=0.01)
        self.assertAlmostEqual(quote.fee_saved_vs_taker, 0.06, places=6)


class NoSide(unittest.TestCase):
    def setUp(self):
        self.quote = maker.compute_maker_quote("no", bid=0.42, ask=0.48)

    def test_prices_the_no_contract_against_a_yes_sell_one_tick_up(self):
        # Selling YES at 0.43 is buying NO at 0.57.
        self.assertAlmostEqual(self.quote.limit_price, 0.57, places=6)

    def test_requote_band_is_the_book_seen_from_the_other_side(self):
        self.assertAlmostEqual(self.quote.requote_upper, 0.58, places=6)
        self.assertAlmostEqual(self.quote.requote_lower, 0.56, places=6)


class NoQuote(unittest.TestCase):
    def test_a_one_tick_spread_leaves_no_room(self):
        quote = maker.compute_maker_quote("yes", bid=0.47, ask=0.48)
        self.assertIsNone(quote.limit_price)
        self.assertIn("too tight", quote.reason)

    def test_exactly_two_ticks_is_wide_enough(self):
        quote = maker.compute_maker_quote("yes", bid=0.46, ask=0.48)
        self.assertAlmostEqual(quote.limit_price, 0.47, places=6)

    def test_an_inverted_book_is_refused(self):
        quote = maker.compute_maker_quote("yes", bid=0.60, ask=0.40)
        self.assertIsNone(quote.limit_price)
        self.assertIn("invalid book", quote.reason)

    def test_prices_off_the_board_are_refused(self):
        quote = maker.compute_maker_quote("yes", bid=-0.1, ask=0.4)
        self.assertIsNone(quote.limit_price)
        self.assertIn("invalid book", quote.reason)

    def test_an_unknown_side_is_refused(self):
        quote = maker.compute_maker_quote("sideways", bid=0.42, ask=0.48)
        self.assertIsNone(quote.limit_price)
        self.assertIn("invalid side", quote.reason)

    def test_a_wider_tick_needs_a_wider_spread(self):
        # Six cents is three ticks at 2c, so it quotes; at 5c ticks it cannot.
        self.assertIsNotNone(maker.compute_maker_quote("yes", 0.42, 0.48, tick=0.02).limit_price)
        self.assertIsNone(maker.compute_maker_quote("yes", 0.42, 0.48, tick=0.05).limit_price)


if __name__ == "__main__":
    unittest.main()
