"""Full GPT-DOUG-LLM human+mechanical embodiment source contract tests."""
from __future__ import annotations

from copy import deepcopy
import unittest

from scripts import validate_humanoid_mech as gate


class HumanoidMechTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = gate.read(gate.BODY)
        cls.cl1 = gate.read(gate.CL1)
        cls.registry = gate.read(gate.REGISTRY)
        cls.global_ontology = gate.read(gate.GLOBAL)
        cls.bio = gate.read(gate.BIO)

    def validate(self, body=None, cl1=None, registry=None, global_ontology=None, bio=None):
        return gate.validate(
            self.body if body is None else body,
            self.cl1 if cl1 is None else cl1,
            self.registry if registry is None else registry,
            self.global_ontology if global_ontology is None else global_ontology,
            self.bio if bio is None else bio,
        )

    def test_complete_verified_source_ontology(self):
        self.assertEqual(self.validate(), [])
        self.assertEqual(gate.main(), 0)

    def test_mech_parameters_are_from_real_terminal_skeleton(self):
        source = gate.mechanical.mech_ontology(body_mass_kg=70)
        self.assertEqual(len(source["components"]), 19)
        self.assertEqual(len(self.body["relations"]), 18)
        for c in source["components"]:
            found = next(x for x in self.body["components"] if x["id"] == c["id"].split("/")[-1])
            self.assertEqual(found["anchor_xyz"], c["anchor_model_xyz"])
            self.assertEqual(found["joint_type"], c["joint_type"])
            self.assertEqual(found["axes_limits_deg"], c["axes_limits_deg"])
            self.assertAlmostEqual(found["nominal_length_m"], c["nominal_length_m"])
        self.assertFalse(self.body["hardware_connected"])

    def test_xunia_eight_planes_are_explicitly_declared_only(self):
        self.assertEqual(len(self.body["ecosystem_planes"]), 8)
        for p in self.body["ecosystem_planes"]:
            self.assertEqual(p["link_state"], "DECLARED_ARCHITECTURAL_EMBODIMENT")
        altered = deepcopy(self.body)
        altered["ecosystem_planes"][0]["link_state"] = "ACTUAL_PHYSICAL_CONNECTION"
        self.assertTrue(any("embodied division" in x for x in self.validate(body=altered)))

    def test_cannot_fabricate_robotic_or_biological_control(self):
        for field in ("hardware_connected", "biological_measurements", "actuation_enabled", "autonomous_operation"):
            altered = deepcopy(self.body)
            altered[field] = True
            with self.subTest(field=field):
                self.assertTrue(any("physical" in x for x in self.validate(body=altered)))

    def test_missing_or_tampered_canonical_joints_fail(self):
        altered = deepcopy(self.body)
        altered["components"][0]["anchor_xyz"][0] = 99
        self.assertTrue(any("coordinates" in x for x in self.validate(body=altered)))
        altered = deepcopy(self.body)
        altered["components"][0]["joint_type"] = "wheel_motor"
        self.assertTrue(any("hierarchy/joint" in x for x in self.validate(body=altered)))
        altered = deepcopy(self.body)
        altered["components"].pop()
        self.assertTrue(any("19-node" in x for x in self.validate(body=altered)))

    def test_no_unverified_biological_center_telemetry(self):
        bio = deepcopy(self.bio)
        for b in bio["externalOntologies"]:
            if b["id"] == "gpt-doug-human-mech":
                b["physical_hardware_connected"] = True
        self.assertTrue(any("Biological Data Center" in x for x in self.validate(bio=bio)))
        registry = deepcopy(self.registry)
        registry.pop("humanoid_mech_embodiment")
        self.assertTrue(any("central registry" in x for x in self.validate(registry=registry)))


if __name__ == "__main__":
    unittest.main()
