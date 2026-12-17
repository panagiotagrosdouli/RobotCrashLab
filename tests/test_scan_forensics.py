import math
import struct
import unittest
from robotcrashlab.scan_forensics import scan,records,summarize

def fixture(ranges,frame=b"laser\0"):
    b=b"\0\1\0\0"+struct.pack("<iII",4,100,len(frame))+frame
    b+=b"\0"*((-(len(b)-4))%4)
    return b+struct.pack("<7fI",-3.14,3.14,.017,0,.1,.08,8,len(ranges))+struct.pack(f"<{len(ranges)}f",*ranges)+struct.pack("<I",0)

class ScanTests(unittest.TestCase):
    def test_decode(self):
        r=scan(fixture([.44,1.8,float("inf"),float("nan"),.01]))
        self.assertEqual(r["beam_count"],5);self.assertEqual(r["valid_count"],2)
        self.assertEqual(r["nan_count"],1);self.assertEqual(r["inf_count"],1)
        self.assertAlmostEqual(r["minimum_m"],.44,places=5)
        self.assertEqual(r["below_0_5m"],1)
    def test_frame_padding(self):
        self.assertEqual(scan(fixture([2.0],b"long_frame\0"))["minimum_m"],2.0)
    def test_truncated_record(self):
        with self.assertRaises(ValueError):list(records(b"\x05"+struct.pack("<Q",10)+b"a"))
    def test_gap(self):
        def row(t,r):return {"stamp_ns":t,"minimum_m":r}
        raw=[row(0,2.),row(100000000,1.),row(400000000,.4)]
        rel=[raw[0],raw[2]]
        s=summarize({"/crashlab/scan_raw":raw,"/scan":rel})
        self.assertEqual(s["raw_stamps_missing_from_relay"],1)
        self.assertEqual(len(s["gap_windows"]),1)
        self.assertEqual(s["gap_windows"][0]["raw_during_gap"][0]["minimum_m"],1.)
