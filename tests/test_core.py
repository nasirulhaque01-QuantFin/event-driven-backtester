import unittest

from quant_portfolio.pipeline import _holm


class EventStudyTests(unittest.TestCase):
    def test_holm_adjustment_restores_horizon_keys(self):
        self.assertEqual(_holm({1: 0.25, 2: 0.01, 5: 0.04}), {1: 0.25, 2: 0.03, 5: 0.08})
