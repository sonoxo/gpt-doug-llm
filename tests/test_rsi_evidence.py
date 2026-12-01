"""Non-networking tests for the GPT-DOUG-LLM RSI source and ontology ledger."""
from __future__ import annotations

import copy
import unittest

from scripts import validate_rsi_evidence as gate


class RSIEvidenceContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = gate.load(gate.CATALOG)
        cls.graph = gate.load(gate.GRAPH)
        cls.registry = gate.load(gate.REGISTRY)
        cls.global_ontology = gate.load(gate.GLOBAL)
        cls.policy = gate.load(gate.POLICY)
        cls.cl1 = gate.load(gate.CL1)

    def check(self, catalog=None, graph=None, registry=None, global_ontology=None,
              policy=None, cl1=None):
        return gate.validate(
            self.catalog if catalog is None else catalog,
            self.graph if graph is None else graph,
            self.registry if registry is None else registry,
            self.global_ontology if global_ontology is None else global_ontology,
            self.policy if policy is None else policy,
            self.cl1 if cl1 is None else cl1,
        )

    def test_valid_source_linked_ontology(self):
        self.assertEqual(self.check(), [])
        self.assertEqual(gate.main(), 0)
        self.assertEqual(len(self.catalog["source_records"]), 13)
        self.assertEqual(len(self.graph["nodes"]), 19)
        self.assertEqual(len(self.graph["edges"]), 19)

    def test_media_claim_cannot_be_demoted_to_ai_fact(self):
        c = copy.deepcopy(self.catalog)
        row = next(r for r in c["source_records"] if r["id"] == "fox-lipson-20261130")
        row["evidence_grade"] = "verified_agi"
        self.assertTrue(any("media prediction" in e for e in self.check(catalog=c)))

    def test_no_execution_or_third_party_ingestion(self):
        for field in ("active_learning", "auto_install", "auto_run", "auto_merge", "hardware_connected"):
            c = copy.deepcopy(self.catalog)
            c[field] = True
            with self.subTest(field=field):
                self.assertTrue(self.check(catalog=c))
        c = copy.deepcopy(self.catalog)
        c["source_records"][0]["artifact_handling"] = "EXECUTE_REMOTE_SOURCE"
        self.assertTrue(any("rights/execution" in e for e in self.check(catalog=c)))

    def test_source_provenance_must_be_https_and_allowlisted(self):
        for url in ("http://metr.org/old", "https://evil.example/paper",
                    "https://github.com.attacker.example/a", "file:///etc/passwd"):
            c = copy.deepcopy(self.catalog)
            c["source_records"][0]["url"] = url
            with self.subTest(url=url):
                self.assertTrue(any("unsafe source URL" in e for e in self.check(catalog=c)))

    def test_dangling_relationship_and_unauthorized_scope_fail(self):
        g = copy.deepcopy(self.graph)
        g["edges"][0]["to"] = "unknown-robot-runtime"
        self.assertTrue(any("relation" in e for e in self.check(graph=g)))
        g = copy.deepcopy(self.graph)
        g["edges"][0]["execution_authority"] = True
        self.assertTrue(any("relation" in e for e in self.check(graph=g)))
        g = copy.deepcopy(self.graph)
        g["invariants"]["auto_merge"] = True
        self.assertTrue(any("invariants" in e for e in self.check(graph=g)))

    def test_parent_registry_and_human_approval_are_required(self):
        r = copy.deepcopy(self.registry)
        r["rsi_external_evidence"].pop("ontology")
        self.assertTrue(any("registry" in e for e in self.check(registry=r)))
        p = copy.deepcopy(self.policy)
        p["bounds"]["auto_merge"] = True
        self.assertTrue(any("human-controlled" in e for e in self.check(policy=p)))
        g = copy.deepcopy(self.graph)
        g["edges"] = [e for e in g["edges"] if e["relationship"] != "REQUIRES_HUMAN_REVIEW"]
        self.assertTrue(any("human-review" in e for e in self.check(graph=g)))

    def test_published_source_claims_cannot_be_future_dated(self):
        c = copy.deepcopy(self.catalog)
        c["source_records"][0]["published_at"] = "2099-12-01"
        self.assertTrue(any("future" in e for e in self.check(catalog=c)))

    def test_cl1_is_not_evidence_of_real_biological_hardware(self):
        cl1 = copy.deepcopy(self.cl1)
        cl1["device_state"]["physical_cl1_connected"] = True
        self.assertTrue(any("CL1 simulator" in e for e in self.check(cl1=cl1)))


if __name__ == "__main__":
    unittest.main()
