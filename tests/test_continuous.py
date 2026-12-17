import unittest
from math import pi
from robotcrashlab.continuous import Pose, advance, run, segment_clearance, WHEEL_RADIUS

class ContinuousTests(unittest.TestCase):
    def test_straight(self):
        p=advance(Pose(0,0,0),2,2,1)
        self.assertAlmostEqual(p.x,2*WHEEL_RADIUS)
        self.assertAlmostEqual(p.y,0)
    def test_rotation(self):
        p=advance(Pose(0,0,0),-2,2,1)
        self.assertAlmostEqual(p.x,0)
        self.assertAlmostEqual(p.y,0)
        self.assertGreater(p.yaw,0)
    def test_between_samples(self):
        self.assertLess(segment_clearance(Pose(0,0,0),Pose(2,0,0),(1,0,.2)),0)
    def test_clean(self):
        self.assertTrue(run("clean","abort")["success"])
        self.assertEqual(run("clean","abort"),{**run("clean","recover"),"policy":"abort"})
    def test_faults(self):
        for regime in ("dropout","stall","block","combined"):
            with self.subTest(regime=regime):
                self.assertFalse(run(regime,"abort")["success"])
                result=run(regime,"recover")
                self.assertTrue(result["success"])
                self.assertFalse(result["collision"])
                self.assertLess(result["goal_error_m"],.08)
