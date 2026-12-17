import unittest
from robotcrashlab.paired import interval,quantile,analyze
from robotcrashlab.quality_gate import benchmark
class TestPaired(unittest.TestCase):
    def test_constant(self):
        self.assertEqual(interval([2,2,2],100)["ci95"],[2,2])
    def test_reproducibility(self):
        self.assertEqual(interval([-1,0,2],100),interval([-1,0,2],100))
    def test_end_to_end(self):
        r=analyze(benchmark(2,30),100)
        self.assertTrue(r["groups"])
        for g in r["groups"].values():
            for m in g.values():self.assertEqual(m["n"],2)
