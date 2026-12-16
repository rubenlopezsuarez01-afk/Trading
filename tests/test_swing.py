import unittest

from _load import load

swing = load("trader-timemachine", "swing")


def series(values):
    import datetime
    d0 = datetime.date(2025, 1, 1)
    return [(d0 + datetime.timedelta(days=i), float(v)) for i, v in enumerate(values)]


class Swing(unittest.TestCase):
    def test_yahoo_symbols(self):
        self.assertEqual(swing.yahoo_symbol("BRK.B"), "BRK-B")
        self.assertEqual(swing.yahoo_symbol("0992.HK"), "0992.HK")
        self.assertEqual(swing.yahoo_symbol("ASML.AS"), "ASML.AS")

    def test_replay_measures_the_hold_after_each_signal(self):
        # a steady climb: every day is a 20-day closing-high breakout
        closes = series([100 + i for i in range(60)])
        rets = swing.replay(closes, "breakout_20d", hold=5)
        self.assertEqual(len(rets), 60 - 30 - 5)
        self.assertAlmostEqual(rets[0], (135 / 130 - 1) * 100)
        self.assertEqual(swing.replay(closes, "oversold", hold=5), [])

    def test_summary_takes_off_the_round_trip_fee(self):
        st = swing.summarise([5.0, 3.0, -2.0, 1.0], fee_pct=4.0)
        self.assertEqual(st["signals"], 4)
        self.assertEqual(st["median_pct"], 2.0)
        self.assertEqual(st["positive_pct"], 75)
        self.assertEqual(st["beats_fees_pct"], 25)  # only +5 % clears a 4 % round trip
        self.assertEqual(st["worst_pct"], -2.0)
        self.assertIsNone(swing.summarise([]))

    def test_analyse_and_rank(self):
        up = swing.analyse("UP", series([100 + i for i in range(80)]), 5, 4.0)
        self.assertIn("breakout_20d", up["today"])
        self.assertGreater(swing.score(up), swing.score({"history": []}))
        self.assertEqual(swing.baseline(series([100 + i for i in range(60)]), hold=5),
                         round(sorted((100 + i + 5) / (100 + i) * 100 - 100 for i in range(30, 55))[12], 2))
        self.assertIn("edge_pct", up["history"][0])
        self.assertEqual(swing.analyse("NEW", series(range(10)), 5, 0)["error"], "not enough history")
