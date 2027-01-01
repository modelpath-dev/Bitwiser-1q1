"""Offline checks of RunStats.decode speed (no model, GPU or inference process)."""

import sys
import unittest
from unittest.mock import Mock, patch

with patch.dict(sys.modules, {"psutil": Mock()}):
    from inference import RunStats


class RunStatsTests(unittest.TestCase):
    def test_tokens_per_s_uses_eval_time_not_total_elapsed(self):
        # 10 s total includes slow model load; only 1.5 s is decode.
        stats = RunStats(tokens=30, elapsed_s=10, peak_rss_bytes=0, eval_ms=1500)
        self.assertEqual(stats.tokens_per_s, 20.0)

    def test_tokens_per_s_is_none_when_parts_are_missing(self):
        self.assertIsNone(RunStats(tokens=None, elapsed_s=10, peak_rss_bytes=0, eval_ms=1500).tokens_per_s)
        self.assertIsNone(RunStats(tokens=0, elapsed_s=10, peak_rss_bytes=0, eval_ms=1500).tokens_per_s)
        self.assertIsNone(RunStats(tokens=30, elapsed_s=10, peak_rss_bytes=0, eval_ms=None).tokens_per_s)
        self.assertIsNone(RunStats(tokens=30, elapsed_s=10, peak_rss_bytes=0, eval_ms=0).tokens_per_s)


if __name__ == "__main__":
    unittest.main()
