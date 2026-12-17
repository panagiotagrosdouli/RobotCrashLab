import json,tempfile,unittest
from pathlib import Path
from robotcrashlab.demo_audit import audit,digest,REQUIRED

class TestDemoAudit(unittest.TestCase):
    def fixture(self,root):
        for name in REQUIRED:(root/name).write_text("{}")
        (root/"mission.json").write_text(json.dumps({"passed":False,"status":6,"trace":[{"t":0,"truth":[0,0]},{"t":1,"truth":[1,0]}]}))
        (root/"evidence_receipt.json").write_text(json.dumps({"passed":False,"sha256":{}}))
        (root/"SHA256SUMS").write_text("".join(f"{digest(root/n)}  {n}\n" for n in sorted(REQUIRED)))
    def test_failed_mission_retained(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root);r=audit(root)
            self.assertTrue(r["integrity_passed"]);self.assertEqual(r["mission_outcome"],"failed_or_incomplete")
            self.assertEqual(r["sampled_truth_displacement_m"],1)
    def test_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root);(root/"mission.mp4").write_text("tampered")
            with self.assertRaises(ValueError):audit(root)
    def test_path_escape(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.fixture(root)
            (root/"SHA256SUMS").write_text("a"*64+"  ../outside\n")
            with self.assertRaises(ValueError):audit(root)
