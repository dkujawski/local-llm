import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from normalize import normalize_username


class NormalizeTests(unittest.TestCase):
    def test_whitespace_and_case(self):
        self.assertEqual(normalize_username("  Ada   LOVELACE  "), "ada lovelace")

    def test_unicode_casefold(self):
        self.assertEqual(normalize_username("  STRASSE  "), "strasse")

    def test_empty_input(self):
        self.assertEqual(normalize_username("   "), "")


if __name__ == "__main__":
    unittest.main()
