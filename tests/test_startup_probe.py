import unittest
from robotcrashlab.startup_probe import StartupProbe

class StartupTests(unittest.TestCase):
    def populated(self):
        p=StartupProbe()
        for k in ("odom","scan","pose","tf"):
            for _ in range(3):p.observe(k)
        return p
    def test_requires_advancing_clock(self):
        p=self.populated()
        for _ in range(3):p.observe("clock",0)
        self.assertFalse(p.result()["passed"])
        p.observe("clock",500000000)
        self.assertTrue(p.result()["passed"])
    def test_missing_stream(self):
        p=StartupProbe()
        for t in (0,250000000,500000000):p.observe("clock",t)
        self.assertFalse(p.result()["passed"])
    def test_clock_regression(self):
        p=self.populated()
        for t in (0,500000000,100000000,700000000):p.observe("clock",t)
        self.assertFalse(p.result()["passed"])
    def test_unknown_stream(self):
        with self.assertRaises(ValueError):StartupProbe().observe("unknown")
