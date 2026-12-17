import unittest
from robotcrashlab.core import Scenario, run, path, benchmark
class TestRecovery(unittest.TestCase):
    def test_clean(self):
        r=benchmark(); self.assertEqual(r['clean_stop']['steps'],6); self.assertTrue(r['clean_replan']['success'])
    def test_fault(self):
        r=benchmark(); self.assertFalse(r['fault_stop']['success']); self.assertTrue(r['fault_replan']['success']); self.assertNotIn((3,1),r['fault_replan']['trace'])
    def test_no_route(self):
        self.assertIsNone(path((0,0),(2,0),(3,1),{(1,0)}))
    def test_limit(self): self.assertFalse(run(Scenario(limit=1),True)['success'])
