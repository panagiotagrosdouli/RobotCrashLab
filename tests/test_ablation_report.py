import json
import tempfile
import unittest
from pathlib import Path
from robotcrashlab.ablation_report import summarize, summarize_arm, markdown

class AblationTests(unittest.TestCase):
    def test_missing_arms_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            r=summarize(Path(d),123)
            self.assertEqual(len(r["arms"]),4)
            self.assertEqual(r["passed_arms"],0)
            self.assertFalse(r["all_arms_observed"])
    def fixture(self,folder,variant="scan_matching",mode="fault",passed=True,receipt=True):
        folder.mkdir(exist_ok=True)
        (folder/"slam_variant.txt").write_text(variant)
        (folder/"mission.json").write_text(json.dumps({"slam_variant":variant,"passed":passed,"status":4 if passed else 6,
            "map_snapshots":[{"label":"before_retry","connectivity":{"connected":False,"reachable_cells":12}}]}))
        (folder/"evidence_receipt.json").write_text(json.dumps({"mode":mode,"passed":receipt}))
        (folder/"gate.json").write_text(json.dumps({"dropped":19 if mode=="fault" else 0}))
    def test_mission_pass_evidence_fail(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"arm";self.fixture(p,receipt=False)
            a=summarize_arm(p,"fault","scan_matching")
            self.assertEqual(a["state"],"failed")
            self.assertTrue(a["mission_passed"])
            self.assertFalse(a["evidence_passed"])
            self.assertFalse(a["snapshots"][0]["connected"])
    def test_variant_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"arm";self.fixture(p)
            self.assertEqual(summarize_arm(p,"fault","odometry_only")["state"],"invalid")
    def test_complete_table(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            from robotcrashlab.ablation_report import ARMS
            for name,(mode,variant) in ARMS.items():self.fixture(p/name,variant,mode,passed=mode=="clean",receipt=mode=="clean")
            r=summarize(p,42)
            self.assertTrue(r["all_arms_observed"])
            self.assertEqual(r["passed_arms"],2)
            self.assertIn("odometry_only",markdown(r))
    def test_missing_receipt_not_success(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"arm";self.fixture(p)
            (p/"evidence_receipt.json").unlink()
            self.assertNotEqual(summarize_arm(p,"fault","scan_matching")["state"],"passed")
