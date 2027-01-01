import sys
import unittest
from unittest.mock import Mock, patch

with patch.dict(sys.modules, {"psutil": Mock()}):
    from inference import RunStats


class RunStatsTest(unittest.TestCase):
    def test_decode_speed_uses_eval_time_only(self):
        stats = RunStats(tokens=30, elapsed_s=10, peak_rss_bytes=0, eval_ms=1500)
        self.assertEqual(stats.tokens_per_s, 20.0)

    def test_decode_speed_is_none_without_tokens_or_eval_time(self):
        for tokens, eval_ms in ((None, 1500), (30, None), (30, 0)):
            with self.subTest(tokens=tokens, eval_ms=eval_ms):
                stats = RunStats(
                    tokens=tokens, elapsed_s=10, peak_rss_bytes=0, eval_ms=eval_ms
                )
                self.assertIsNone(stats.tokens_per_s)
