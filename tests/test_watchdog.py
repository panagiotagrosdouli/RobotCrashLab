import unittest
from robotcrashlab.watchdog import Watchdog
class WatchdogTests(unittest.TestCase):
    def test_initial_and_recovery(self):
        w=Watchdog()
        self.assertFalse(w.check(0))
        for t in (0,.05,.1):w.observe(t)
        self.assertTrue(w.check(.2))
        self.assertFalse(w.check(.5))
        w.observe(.6);w.observe(.65)
        self.assertFalse(w.check(.66))
        w.observe(.7)
        self.assertTrue(w.check(.71))
    def test_gap_detected_on_observation(self):
        w=Watchdog()
        for t in (0,.05,.1):w.observe(t)
        w.observe(1)
        self.assertFalse(w.check(1))
    def test_invalid(self):
        with self.assertRaises(ValueError):Watchdog(timeout=0)
        w=Watchdog();w.observe(2)
        with self.assertRaises(ValueError):w.observe(1)
