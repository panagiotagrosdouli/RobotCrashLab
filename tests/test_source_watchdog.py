import unittest
from robotcrashlab.source_watchdog import SourceWatchdog,trial,benchmark

class TestSourceWatchdog(unittest.TestCase):
    def test_replay_rejection(self):
        w=SourceWatchdog(recovery_samples=1)
        self.assertTrue(w.observe(0.1,0.05))
        self.assertFalse(w.observe(0.2,0.05))
        self.assertFalse(w.check(0.4))
    def test_future_and_stale(self):
        w=SourceWatchdog()
        self.assertFalse(w.observe(1,2))
        self.assertFalse(w.observe(1,0.1))
    def test_replay_detection(self):
        r=trial(0,"replay")
        self.assertLess(r["source"]["unsafe_enabled_ticks"],r["receipt"]["unsafe_enabled_ticks"])
    def test_clean_and_repeatable(self):
        a=benchmark(2,30)
        self.assertEqual(a,benchmark(2,30))
        self.assertEqual(len(a["rows"]),10)
