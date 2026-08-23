import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from pricing import final_price


class PricingTests(unittest.TestCase):
    def test_below_threshold(self):
        self.assertEqual(final_price(99, 5), 104)

    def test_threshold_is_inclusive(self):
        self.assertEqual(final_price(100, 5), 95)

    def test_above_threshold(self):
        self.assertEqual(final_price(200, 5), 185)


if __name__ == "__main__":
    unittest.main()
