import unittest
from robotcrashlab.recorded_timing import replay,times_from
class TestRecordedTiming(unittest.TestCase):
    def test_replay(self):
        r=replay([i*.02 for i in range(100)],"replay")
        self.assertIsNone(r["receipt"]["detection_s"])
        self.assertIsNotNone(r["strict"]["detection_s"])
    def test_mixed(self):
        r=replay([i*.02 for i in range(100)],"mixed")
        self.assertLess(r["strict"]["enabled_fault_slots"],r["source"]["enabled_fault_slots"])
    def test_invalid(self):
        with self.assertRaises(ValueError):times_from(b"0\n0")
