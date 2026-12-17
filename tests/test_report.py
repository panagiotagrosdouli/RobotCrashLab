import unittest
from robotcrashlab.report import render
class ReportTests(unittest.TestCase):
    def test_missing_data(self):
        r=render({"passed":False,"trace":[]})
        self.assertIn("FAIL / UNVERIFIED",r)
        self.assertIn("No valid trajectory samples",r)
        self.assertIn("video was not available",r)
    def test_observed_data(self):
        r=render({"passed":True,"trace":[{"truth":[0,0],"odom":[0,0]},{"truth":[1,0],"odom":[.99,0]}],"truth_displacement_m":1.0},True)
        self.assertIn("1.0000",r)
        self.assertIn("mission.mp4",r)
        self.assertIn("<polyline",r)
    def test_escape(self):
        self.assertIn("&lt;script&gt;",render({"reason":"<script>","trace":[]}))
