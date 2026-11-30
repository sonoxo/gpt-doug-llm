"""Regression tests for source-verified GPT-DOUG-LLM CL1 RSI ontology v2."""
from __future__ import annotations

import copy
import unittest

from scripts import validate_cl1_rsi_ontology as gate


class CL1OntologyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cl1 = gate.load(gate.ONTOLOGY)
        cls.registry = gate.load(gate.REGISTRY)
        cls.global_ontology = gate.load(gate.GLOBAL)
        cls.bio = gate.load(gate.BIO)

    def validate(self, cl1=None, registry=None, global_ontology=None, bio=None):
        return gate.validate(
            self.cl1 if cl1 is None else cl1,
            self.registry if registry is None else registry,
            self.global_ontology if global_ontology is None else global_ontology,
            self.bio if bio is None else bio,
        )

    def test_current_repository_contract_passes(self):
        self.assertEqual(self.validate(), [])
        self.assertEqual(gate.main(), 0)

    def test_all_objects_have_real_repository_file_provenance(self):
        self.assertEqual(len(self.cl1["nodes"]), 18)
        self.assertEqual(len(self.cl1["edges"]), 27)
        for node in self.cl1["nodes"]:
            self.assertTrue((gate.ROOT / node["source_path"]).is_file(), node["id"])
            self.assertFalse(node["connected_hardware"])
        self.assertFalse(self.cl1["device_state"]["physical_cl1_connected"])

    def test_no_unverified_hardware_or_autonomous_authority(self):
        cl1 = copy.deepcopy(self.cl1)
        cl1["device_state"]["physical_cl1_connected"] = True
        self.assertTrue(any("hardware" in issue for issue in self.validate(cl1=cl1)))
        cl1 = copy.deepcopy(self.cl1)
        cl1["governance"]["approval_required"] = False
        self.assertTrue(any("approval" in issue for issue in self.validate(cl1=cl1)))

    def test_protected_graph_is_directed_and_closed(self):
        cl1 = copy.deepcopy(self.cl1)
        cl1["edges"][0]["to"] = "nonexistent"
        self.assertTrue(any("dangling" in issue for issue in self.validate(cl1=cl1)))
        cl1 = copy.deepcopy(self.cl1)
        cl1["edges"][-1] = copy.deepcopy(cl1["edges"][0])
        self.assertTrue(any("duplicated" in issue for issue in self.validate(cl1=cl1)))

    def test_source_missing_or_path_escaping_is_blocked(self):
        cl1 = copy.deepcopy(self.cl1)
        cl1["nodes"][0]["source_path"] = "../.env"
        self.assertTrue(any("source path" in issue for issue in self.validate(cl1=cl1)))
        cl1 = copy.deepcopy(self.cl1)
        cl1["nodes"][0]["source_path"] = "docs/does-not-exist.py"
        self.assertTrue(any("missing" in issue for issue in self.validate(cl1=cl1)))

    def test_bio_crosslink_cannot_claim_real_time_telemetry(self):
        bio = copy.deepcopy(self.bio)
        for link in bio["externalOntologies"]:
            if link.get("id") == "gpt-doug-cl1-rsi-charge-core":
                link["telemetry_shared"] = True
        self.assertTrue(any("reciprocal" in issue for issue in self.validate(bio=bio)))
        cl1 = copy.deepcopy(self.cl1)
        cl1["connected_external_ontologies"][0]["hardware_connected"] = True
        self.assertTrue(any("cross-ontology" in issue for issue in self.validate(cl1=cl1)))

    def test_global_canonical_links_and_existing_bio_nodes_are_retained(self):
        registry = copy.deepcopy(self.registry)
        registry.pop("cl1_rsi_subgraph")
        self.assertTrue(any("registry" in issue for issue in self.validate(registry=registry)))
        global_ontology = copy.deepcopy(self.global_ontology)
        global_ontology["domains"].pop("cl1_rsi_computational_research")
        self.assertTrue(any("global ontology" in issue for issue in self.validate(global_ontology=global_ontology)))
        bio = copy.deepcopy(self.bio)
        bio["nodes"].pop()
        self.assertTrue(any("30-node" in issue for issue in self.validate(bio=bio)))


if __name__ == "__main__":
    unittest.main()
