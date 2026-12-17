import unittest
from robotcrashlab.quality_gate import QualityGate,trial,benchmark
class TestQualityGate(unittest.TestCase):
    def test_clean_commissioning(self):
        g=QualityGate()
        for i in range(6):g.observe(i*.1,i*.1-.01)
        self.assertTrue(g.check(.5))
    def test_mixed_invalid(self):
        r=trial(0,"reordered")
        self.assertLess(r["window"]["enabled_fault_ticks"],r["source"]["enabled_fault_ticks"])
    def test_recovery(self):
        r=trial(0,"replay")
        self.assertIsNotNone(r["window"]["recovery_s"])
    def test_repeat(self):
        self.assertEqual(benchmark(2,30),benchmark(2,30))
