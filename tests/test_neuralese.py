import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from gpt_chaos import neuralese as n
from uap_matrix import UAPMatrixSharedSpace


class NeuraleseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"GPT_DOUG_AI_STOP_DIR": self.tmp.name,
                                          "GPT_DOUG_AI_BLOCK_ALL": "0",
                                          "GPT_DOUG_AI_REQUIRE_STOP_DIRECTORY": "0"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.tmp.cleanup)
        self.model, self.report = n.rsi()

    def test_distinct_corpora(self):
        train = {text for rows in n.TRAIN.values() for text in rows}
        valid = {text for text, _ in n.VALID}
        heldout = {text for text, _ in n.HELDOUT}
        self.assertFalse(train & valid or train & heldout or valid & heldout)

    def test_benchmark(self):
        self.assertEqual(self.report["training_examples"], 48)
        baseline = self.report["baseline"]["validation"]
        selected = self.report["selected"]["validation"]
        self.assertGreaterEqual(selected["correct"], baseline["correct"])
        self.assertEqual(self.report["selected"]["heldout"]["count"], 14)

    def test_determinism_and_review(self):
        packet = self.model.encode("implement software interface")
        self.assertEqual(packet, self.model.encode("implement software interface"))
        self.assertEqual(packet["route"], "engineering")
        self.assertFalse(packet["execution_authority"])
        self.assertNotIn("implement software interface", json.dumps(packet))
        self.assertEqual(n.review(packet, {self.model.model_id})["verdict"], "FORMAT_CHECK_PASSED")

    def test_abstention(self):
        for phrase in ("violet piano ocean", "code", "research rollback", "a the in"):
            packet = self.model.encode(phrase)
            self.assertEqual(packet["route"], "unknown")
            self.assertEqual(n.review(packet, {self.model.model_id})["verdict"], "DISSENT_OR_ABSTAIN")

    def test_tamper(self):
        p = self.model.encode("implement software interface")
        p["route"] = "evidence"
        with self.assertRaises(ValueError):
            n.review(p, {self.model.model_id})

    def test_reject_forged_authority_and_bad_vector(self):
        for key, value in (("execution_authority", True), ("vector", [1, 1, 1, 1, 1, 1]),
                           ("model_id", "foreign"), ("route", "recovery")):
            p = copy.deepcopy(self.model.encode("implement software interface"))
            p[key] = value
            p.pop("sha256")
            p["sha256"] = n.digest(p)
            with self.assertRaises(ValueError):
                n.review(p, {self.model.model_id})

    def test_existing_matrix_publish(self):
        mat = UAPMatrixSharedSpace(state_dir=Path(self.tmp.name) / "matrix")
        p = self.model.encode("implement software interface")
        with self.assertRaises(ValueError):
            n.publish_packet(p, self.model, "GPT_DOUG", str(mat.state_dir))
        self.assertEqual(mat.status()["blackboard_counts"]["EVIDENCE"], 0)
        event = n.publish_packet(p, self.model, "GPT_DOUG", str(mat.state_dir), authorized=True)
        self.assertEqual(event["channel"], "EVIDENCE")
        self.assertEqual(event["policy_status"], "ADVISORY_ONLY")
        self.assertEqual(mat.status()["blackboard_counts"]["EVIDENCE"], 1)
        self.assertNotIn("implement software interface", json.dumps(event))

    def test_stop_latch(self):
        with patch.dict(os.environ, {"GPT_DOUG_AI_BLOCK_ALL": "1"}):
            for fn in (n.train, lambda: self.model.encode("test validation"), n.quantum_demo):
                with self.assertRaises(PermissionError):
                    fn()

    def test_quantum(self):
        q = n.quantum_demo()
        self.assertEqual(q["probabilities"], {"00": .5, "01": 0, "10": 0, "11": .5})
        self.assertFalse(q["quantum_hardware"])


if __name__ == "__main__":
    unittest.main()
