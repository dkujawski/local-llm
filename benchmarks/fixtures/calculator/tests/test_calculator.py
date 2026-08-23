import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from calculator import clamp


class ClampTests(unittest.TestCase):
    def test_inside_interval_is_unchanged(self):
        self.assertEqual(clamp(5, 0, 10), 5)

    def test_values_are_bounded(self):
        self.assertEqual(clamp(-1, 0, 10), 0)
        self.assertEqual(clamp(11, 0, 10), 10)

    def test_invalid_interval_is_rejected(self):
        with self.assertRaises(ValueError):
            clamp(5, 10, 0)


if __name__ == "__main__":
    unittest.main()
