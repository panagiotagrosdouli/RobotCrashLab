import unittest
from robotcrashlab.statistics import paired_effect,evaluate

class TestStatistics(unittest.TestCase):
    def test_constant_effect(self):
        rows=[{"abort":{"success":False},"recover":{"success":True}}]*5
        r=paired_effect(rows,resamples=20)
        self.assertEqual(r["recover_minus_abort"],1)
        self.assertEqual(r["bootstrap_95_percent"],[1,1])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            paired_effect([])
    def test_determinism(self):
        self.assertEqual(evaluate(1,10,20),evaluate(1,10,20))
    def test_all_rows_retained(self):
        result=evaluate(1,11,20)
        self.assertEqual(len(result["rows"]),11)
        self.assertEqual(sum(r["success"]["n"] for r in result["by_regime"].values()),11)
