#!/usr/bin/env python3
"""Verify CL1 humanoid/mech site against canonical skeleton + ecosystem ontology.

No hardware, clinical, Palantir tenant, surveillance, or third-party authority.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import cl1_body_terminal as mechanical  # noqa: E402

BODY = ROOT / "docs/humanoid-mech/body-ontology.json"
CL1 = ROOT / "docs/cl1-rsi-lab/ontology.json"
REGISTRY = ROOT / "ecosystem/registry.v4.json"
GLOBAL = ROOT / "config/global-ontology.json"
BIO = ROOT / "docs/biological-data-center/ontology.json"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate(body: dict, cl1: dict, registry: dict, global_ontology: dict, bio: dict) -> list[str]:
    failures: list[str] = []
    if body.get("schema") != "gpt-doug-llm/humanoid-mech/v1" or body.get("source_repo") != "sonoxo/gpt-doug-llm":
        failures.append("humanoid body schema or canonical repository mismatch")
    if body.get("canonical_mechanics_source") != "scripts/cl1_body_terminal.py" or body.get("canonical_ontology_source") != "docs/cl1-rsi-lab/ontology.json":
        failures.append("mechanical canonical source/reference drift")
    if any(body.get(key) is not False for key in ("hardware_connected", "biological_measurements", "actuation_enabled", "autonomous_operation")):
        failures.append("physical, measured or autonomous hardware claim prohibited")
    if cl1.get("schema") != "gpt-doug-llm/cl1-rsi-ontology/v2" or cl1.get("device_state", {}).get("physical_cl1_connected") is not False:
        failures.append("CL1 ontology not source-verified or claims real physical hardware")
    declared = {x["id"] for x in cl1.get("nodes", [])}
    if len(declared) != 18:
        failures.append("must preserve 18 CL1 source graph nodes")
    components = body.get("components", [])
    relations = body.get("relations", [])
    if not isinstance(components, list) or len(components) != 19 or not isinstance(relations, list) or len(relations) != 18:
        failures.append("mechanical 19-node/18-relation graph incomplete")
        return failures

    # This is the sole canonical source for the linked mechanical dimensions.
    reference = mechanical.mech_ontology(body_mass_kg=70)
    canon = {c["id"].split("/")[-1]: c for c in reference["components"]}
    given = {c.get("id"): c for c in components if isinstance(c, dict)}
    if set(given) != set(canon):
        failures.append("source mechanical segment identity drift")
    if len(given) != len(components):
        failures.append("duplicate mechanical source IDs")
    if abs(body.get("body_reference_mass_kg", 0) - 70) > 1e-10 or abs(body.get("bone_mass_fraction_assumed", 0)-.15) > 1e-10:
        failures.append("modeled body mass or bone share provenance drift")
    for key, original in canon.items():
        point = given.get(key)
        if point is None:
            continue
        expected_parent = original["parent_id"].split("/")[-1] if original["parent_id"] else None
        if point.get("parent") != expected_parent or point.get("joint_type") != original["joint_type"]:
            failures.append(f"mechanical hierarchy/joint changed: {key}")
        if point.get("anchor_xyz") != original["anchor_model_xyz"]:
            failures.append(f"mechanical coordinates changed: {key}")
        if point.get("degrees_of_freedom") != original["degrees_of_freedom"] or point.get("axes_limits_deg") != original["axes_limits_deg"]:
            failures.append(f"mechanical joint range changed: {key}")
        for field, source_field in (
            ("nominal_length_m", "nominal_length_m"),
            ("mass_fraction_of_skeleton", "mass_fraction_of_skeleton"),
            ("estimated_bone_proxy_mass_kg", "estimated_bone_proxy_mass_kg"),
        ):
            actual = point.get(field)
            if type(actual) not in (int, float) or not math.isclose(actual, original[source_field], abs_tol=1e-6):
                failures.append(f"mechanical provenance mismatch: {key} / {field}")
        if point.get("ontology_id") not in declared:
            failures.append(f"unlinked CL1 control-plane object: {key}")

    edges={(r.get("from"),r.get("to"),r.get("type")) for r in relations if isinstance(r,dict)}
    expected={(c["parent"],c["id"],"HAS_CHILD_SEGMENT") for c in components if isinstance(c,dict) and c.get("parent") is not None}
    if edges!=expected or len(edges)!=18:
        failures.append("mech parent/child relations do not match source")
    expected_layers=["skeletal","muscle","mech","circuit","organs"]
    if body.get("visual_layers")!=expected_layers:
        failures.append("body visual layers changed")

    canonical_planes=registry.get("core_planes",[])
    source_by_id={x["id"]:x for x in canonical_planes if isinstance(x,dict)}
    given_planes=body.get("ecosystem_planes",[])
    if len(source_by_id)!=8 or not isinstance(given_planes,list) or len(given_planes)!=8 or body.get("canonical_ecosystem_registry")!="ecosystem/registry.v4.json":
        failures.append("eight core ecosystem planes not retained")
        given_planes=[]
    if len({p.get("id") for p in given_planes if isinstance(p,dict)})!=8:
        failures.append("embodied canonical plane identifiers duplicated")
    for item in given_planes:
        if not isinstance(item,dict):
            failures.append("invalid embodied division")
            continue
        original=source_by_id.get(item.get("id"))
        if original is None or any(item.get(k)!=original.get(k) for k in ("label","role","repo")):
            failures.append("embodied division conflicts with source registry")
        if item.get("body_segment") not in canon or item.get("link_state")!="DECLARED_ARCHITECTURAL_EMBODIMENT":
            failures.append("embodied division not tied to a source-validated joint")

    if registry.get("humanoid_mech_embodiment",{}).get("ontology")!="docs/humanoid-mech/body-ontology.json":
        failures.append("GPT-DOUG central registry is missing body link")
    domain=global_ontology.get("domains",{}).get("human_mechanical_synthetic_visualization",{})
    if domain.get("body_ontology")!="docs/humanoid-mech/body-ontology.json":
        failures.append("global ontology missing human/mech domain")
    if not any(x.get("id")=="gpt-doug-human-mech" and x.get("telemetry_shared") is False and x.get("physical_hardware_connected") is False for x in bio.get("externalOntologies",[])):
        failures.append("Biological Data Center missing non-telemetry-sharing embodiment link")
    return failures


def main() -> int:
    try:
        issues=validate(read(BODY),read(CL1),read(REGISTRY),read(GLOBAL),read(BIO))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("HUMAN+MECH GATE FAIL:",exc)
        return 1
    if issues:
        print("HUMAN+MECH GATE FAIL")
        for issue in issues:
            print(" -",issue)
        return 1
    print("HUMAN+MECH GATE PASS / 19 mechanical links + 18 joints / 8 XUNIA planes / 18 CL1 objects")
    print("Source-derived dimensions, artificial kinematics and authorization boundaries verified")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
