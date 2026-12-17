import math
import struct
import unittest
from robotcrashlab.pose_forensics import attitude, decode_pose, floor_range, analyze

def tf_fixture(pitch):
    data=b"\0\1\0\0"+struct.pack("<IiI",1,5,600000000)
    for s in (b"crashlab\0",b"crashbot\0"):
        data+=b"\0"*((-(len(data)-4))%4)+struct.pack("<I",len(s))+s
    data+=b"\0"*((-(len(data)-4))%8)
    a=math.radians(pitch)/2
    return data+struct.pack("<7d",.371,.0054,.0087,0,math.sin(a),0,math.cos(a))

class PoseTests(unittest.TestCase):
    def test_pitch_decode(self):
        p=decode_pose(tf_fixture(27.85))[0]
        self.assertAlmostEqual(p["pitch_deg"],27.85,places=5)
        self.assertAlmostEqual(p["tilt_deg"],27.85,places=5)
        self.assertEqual(p["stamp_ns"],5600000000)
    def test_floor_prediction(self):
        p=decode_pose(tf_fixture(27.85))[0]
        self.assertAlmostEqual(floor_range(p["z"],p["vertical"]),.444,places=2)
        self.assertIsNone(floor_range(0,1.))
    def test_nearest_pose_and_bound(self):
        p=decode_pose(tf_fixture(27.85))[0]
        result=analyze([p],[{"stamp_ns":5610000000,"minimum_m":.438},
                            {"stamp_ns":5700000000,"minimum_m":1.}])
        self.assertEqual(result["matched_samples"],1)
        self.assertEqual(result["floor_consistent_pairs"],1)
    def test_bad_quaternion(self):
        with self.assertRaises(ValueError):attitude((0,0,0,0))
    def test_world_support_geometry(self):
        import xml.etree.ElementTree as ET
        from pathlib import Path
        root=Path(__file__).resolve().parents[1]
        legacy=ET.parse(root/"gazebo/worlds/navigation_lab.sdf")
        stable=ET.parse(root/"gazebo/worlds/navigation_lab_stable.sdf")
        a=legacy.find(".//model[@name='crashbot']")
        b=stable.find(".//model[@name='crashbot']")
        self.assertIsNone(a.find("link[@name='front_caster']"))
        front=b.find("link[@name='front_caster']")
        self.assertIsNotNone(front)
        self.assertEqual(front.find("pose").text,"0.12 0 0.035 0 0 0")
        self.assertEqual(front.find(".//collision/geometry/sphere/radius").text,"0.035")
        self.assertEqual(b.find("joint[@name='front_caster_joint']/parent").text,"base_link")
        # No changes to the existing robot or obstacle geometry.
        for node in a:
            match=b.find(f"{node.tag}[@name='{node.attrib['name']}']") if "name" in node.attrib else b.find(node.tag)
            self.assertEqual(ET.tostring(node),ET.tostring(match))
