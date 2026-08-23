import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from retry import should_retry


class RetryTests(unittest.TestCase):
    def test_transient_error_before_limit(self):
        self.assertTrue(should_retry(0, 503))
        self.assertTrue(should_retry(2, 429))

    def test_limit_is_exclusive(self):
        self.assertFalse(should_retry(3, 503))
        self.assertFalse(should_retry(4, 503))

    def test_permanent_errors_are_not_retried(self):
        self.assertFalse(should_retry(0, 400))
        self.assertFalse(should_retry(0, 404))


if __name__ == "__main__":
    unittest.main()
