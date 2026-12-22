import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import nq_zswarm as z
from uap_matrix import UAPMatrixSharedSpace

class ZSwarmTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        env=patch.dict(os.environ,{"GPT_DOUG_AI_STOP_DIR":str(self.base/"stop"),"GPT_DOUG_AI_BLOCK_ALL":"0"})
        env.start()
        self.addCleanup(env.stop)

    def test_stages_and_determinism(self):
        report=z.run("map ontology entities")
        self.assertTrue(z.validate_chain(report))
        self.assertEqual([r["role"] for r in report["records"]],list(z.STAGES))
        self.assertEqual(report["chain_head"],z.run("map ontology entities")["chain_head"])
        self.assertEqual(report["records"][0]["data"]["route"],"ontology")
        self.assertEqual(len(report["records"][1]["data"]["candidate_trials"]),5)
        self.assertFalse(report["execution_authority"])
        self.assertNotIn("map ontology entities",json.dumps(report))
        self.assertEqual(report["publication"],"NOT_PUBLISHED")

    def test_abstain_and_schema_review(self):
        a,b=z.demo_snapshots()
        report=z.run("violet piano ocean",a,b)
        self.assertEqual(report["records"][0]["data"]["route"],"unknown")
        self.assertIn("SCHEMA_DRIFT",report["records"][2]["data"]["flags"])
        self.assertEqual(report["records"][4]["data"]["state"],"REVIEW_REQUIRED")
        self.assertFalse(report["records"][4]["data"]["execution_authority"])

    def test_tamper(self):
        report=z.run("verify test outcomes")
        bad=copy.deepcopy(report)
        bad["records"][1]["data"]["selected"]["correct"]=99
        self.assertFalse(z.validate_chain(bad))
        with self.assertRaises(ValueError): z.publish(bad,str(self.base),True)

    def test_publication_existing_only(self):
        report=z.run("map ontology entities")
        state=self.base/"matrix"
        with self.assertRaises(ValueError): z.publish(report,str(state),True)
        self.assertFalse(state.exists())
        m=UAPMatrixSharedSpace(state_dir=state)
        with self.assertRaises(ValueError): z.publish(report,str(state),False)
        receipt=z.publish(report,str(state),True)
        snapshot=m.snapshot()
        event=snapshot["blackboard"]["EVIDENCE"][0]
        self.assertEqual(event["event_id"],receipt)
        self.assertEqual(event["policy_status"],"ADVISORY_ONLY")
        self.assertFalse(event["content"]["execution_authority"])
        self.assertEqual(snapshot["decisions"],{})
        self.assertEqual(snapshot["blackboard"]["ACTION"],[])

    def test_stop_gate(self):
        report=z.run("map ontology entities")
        with patch.dict(os.environ,{"GPT_DOUG_AI_BLOCK_ALL":"1"}):
            with self.assertRaises(PermissionError):z.run("map ontology entities")
            with self.assertRaises(PermissionError):z.publish(report,str(self.base),True)

    def test_cli_from_outside_checkout(self):
        out=subprocess.run([sys.executable,str(Path(z.__file__).resolve()),"--demo"],cwd=self.base,capture_output=True,text=True,check=True)
        self.assertIn("ZSWARM MIND HIVE",out.stdout)
        self.assertIn("CHAIN ............. VERIFIED",out.stdout)
        self.assertIn("REVIEW_REQUIRED",out.stdout)

if __name__=="__main__":
    unittest.main()
