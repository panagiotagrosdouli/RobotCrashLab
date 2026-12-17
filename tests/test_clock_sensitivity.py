import unittest
from robotcrashlab.clock_sensitivity import evaluate
class TestClock(unittest.TestCase):
    def test_positive_offset(self):
        times=[i*.02 for i in range(100)]
        self.assertEqual(evaluate(times,.02)["rejected"],100)
        self.assertEqual(evaluate(times,.02,correction=.02)["rejected"],0)
    def test_clean(self):
        self.assertEqual(evaluate([i*.02 for i in range(100)],0)["disabled"],2)
