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

    def test_strict_invalid_latches(self):
        w=SourceWatchdog(strict=True,recovery_samples=3)
        for t in (0.1,0.2,0.3):self.assertTrue(w.observe(t,t-.02))
        self.assertTrue(w.check(.3))
        self.assertFalse(w.observe(.4,.1))
        self.assertFalse(w.check(.4))
        for t in (.5,.6):w.observe(t,t-.02)
        self.assertFalse(w.check(.6))
        w.observe(.7,.68)
        self.assertTrue(w.check(.7))

    def test_strict_reordered_fault(self):
        r=trial(0,"reordered")
        self.assertTrue(r["strict_source"]["fault_detected"])
        self.assertLess(r["strict_source"]["unsafe_enabled_ticks"],r["source"]["unsafe_enabled_ticks"])
        self.assertTrue(r["strict_source"]["recovery_observed_after_detection"])

    def test_clean_strict_no_extra_downtime(self):
        r=trial(4,"clean")
        self.assertEqual(r["strict_source"]["healthy_disabled_ticks"],r["source"]["healthy_disabled_ticks"])

    def test_recovery_not_reported_for_missed_fault(self):
        r=benchmark(3)["summary"]["replay"]["receipt"]
        self.assertEqual(r["recovery_latency_s"]["observed"],0)
        self.assertIsNone(r["recovery_latency_s"]["mean_detected"])
