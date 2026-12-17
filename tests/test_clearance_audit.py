import math
from pathlib import Path
import unittest
from robotcrashlab.clearance_audit import clearance, audit, load_obstacles
class ClearanceTests(unittest.TestCase):
    def box(self,yaw=0):
        return dict(name="wall",x=0,y=0,yaw=yaw,hx=1.,hy=.5)
    def test_outside_inside_touching(self):
        self.assertAlmostEqual(clearance(2,0,self.box(),.23),.77)
        self.assertAlmostEqual(clearance(0,0,self.box(),.23),-.73)
        self.assertAlmostEqual(clearance(1.23,0,self.box(),.23),0)
    def test_rotated(self):
        self.assertAlmostEqual(clearance(0,2,self.box(math.pi/2),.23),.77)
    def test_overlap_retained(self):
        a=audit([dict(stamp_ns=0,x=2,y=0),dict(stamp_ns=100000000,x=0,y=0)],[self.box()])
        self.assertEqual(a["overlap_samples"],1)
        self.assertFalse(a["positive_sampled_clearance"])
        self.assertAlmostEqual(a["max_sample_gap_s"],.1)
    def test_native_world(self):
        p=Path(__file__).resolve().parents[1]/"gazebo/worlds/navigation_lab_stable.sdf"
        b=load_obstacles(p)
        self.assertEqual(len(b),6)
        self.assertTrue(all(not x["name"].startswith("floor/") for x in b))
        self.assertGreater(min(clearance(0,0,x,.23) for x in b),1)
    def test_no_samples_not_pass(self):
        with self.assertRaises(ValueError):audit([], [self.box()])
