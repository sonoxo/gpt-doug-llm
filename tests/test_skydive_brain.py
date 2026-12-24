import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import nq_skydive_brain as b


class SkydiveBrainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {"GPT_DOUG_AI_STOP_DIR": self.tmp.name,"GPT_DOUG_AI_BLOCK_ALL":"0"})
        env.start()
        self.addCleanup(env.stop)
        self.key = b"fixture key for testing only" * 2
        self.base = b.sd.normalize(b.sd.demo(),self.key,"SYNTHETIC",250)
        raw = b.sd.demo()
        raw["nodes"].append({"ID":"new-node","Metadata":{"Type":"bridge"},"PrivateField":"never export this"})
        self.changed = b.sd.normalize(raw,self.key,"SYNTHETIC",250)

    def resign(self, s):
        s["sha256"] = b.sd.digest({k:v for k,v in s.items() if k!="sha256"})
        return s

    def test_observe_and_route(self):
        r = b.analyze(self.changed,self.base)
        self.assertEqual(r["summary"]["node_count"],4)
        self.assertEqual(r["comparison"]["comparison"]["nodes"]["newly_observed"],1)
        self.assertIn("SCHEMA_DRIFT",r["flags"])
        self.assertEqual([p["neuralese"]["route"] for p in r["proposals"]],["evidence","ontology","verification"])
        self.assertFalse(r["execution_authority"])
        self.assertNotIn("never export this",json.dumps(r))
        self.assertNotIn("new-node",json.dumps(r))
        self.assertEqual(r["quantum"]["probabilities"]["00"],.5)

    def test_tampered_and_rehashed_forgery(self):
        bad=copy.deepcopy(self.base)
        bad["summary"]["node_count"]=100
        with self.assertRaises(ValueError): b.analyze(bad)
        with self.assertRaises(ValueError): b.analyze(self.resign(bad))
        bad=copy.deepcopy(self.base)
        bad["nodes"][0]["id"]="192.0.2.1"
        with self.assertRaises(ValueError): b.analyze(self.resign(bad))

    def test_incomparable_source_scope(self):
        different=b.sd.normalize(b.sd.demo(),self.key,"SYNTHETIC",250,scope="another")
        with self.assertRaises(ValueError): b.analyze(different,self.base)

    def test_missing_counter_preserved_and_truncation(self):
        raw=b.sd.demo()
        raw["flows"][0]["Metric"]={}
        current=b.sd.normalize(raw,self.key,"SYNTHETIC",3)
        self.assertIsNone(current["flows"][0]["counters"]["ABBytes"])
        r=b.analyze(current)
        self.assertIn("POSSIBLY_TRUNCATED",r["flags"])
        self.assertFalse(r["execution_authority"])

    def test_stop(self):
        with patch.dict(os.environ,{"GPT_DOUG_AI_BLOCK_ALL":"1"}):
            with self.assertRaises(PermissionError): b.analyze(self.base)

    def test_standalone_launch(self):
        out=subprocess.run([sys.executable,str(Path(b.__file__).resolve()),"demo"],cwd=self.tmp.name,capture_output=True,text=True,check=True)
        self.assertIn("SKYDIVE BRAIN",out.stdout)
        self.assertIn("SCHEMA_DRIFT",out.stdout)
        self.assertIn("NO AUTOMATIC ACTION",out.stdout)

if __name__ == "__main__":
    unittest.main()
