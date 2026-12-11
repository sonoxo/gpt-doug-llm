# XUNIA secure engineering simulation baseline

Status: proposed, unclassified/public-only research. Not NSA approved, not an ATO, not a CUI or classified environment.

## Boundary and default-deny policy
- Accept only public or synthetic engineering datasets, with license, source, and integrity provenance. Do not collect employer-internal records or use unauthorized third-party resources.
- Simulation only: no physical actuator control, no connections to production operational technology (OT), no direct autonomous execution by LLMs.
- Separate ingestion, model execution, simulation, and review; disable network access by default in the execution sandbox. Treat model output and retrieved content as untrusted.
- Enforce least privilege and MFA for human administration; use scoped, short-lived service credentials. Keep secrets out of Git and logs.
- Require explicit human review and independent verification before promoting any RSI-proposed change. No self-approval or autonomous production deployment.
- Pin dependencies and verify digests; maintain a software bill of materials (SBOM), scan dependencies and secrets, and preserve build provenance.
- Record policy decisions, identities, artifact hashes and timestamps in protected audit storage; do not log sensitive payloads. Test recovery and incident response.
- Use synthetic telemetry. Do not represent simulations as verified hardware behavior.

## Control alignment (design targets, not assessed controls)
| Area | Reference | Evidence to collect |
| --- | --- | --- |
| Identity and least privilege | NIST SP 800-53 AC-2, AC-3, AC-6, IA-2 | Access matrix, MFA and access tests |
| Segmentation and boundaries | SC-7, AC-4 | Network policy, blocked-flow test |
| Audit and monitoring | AU-2, AU-6, AU-9 | Protected logs and review evidence |
| Configuration and supply chain | CM-2, CM-3, SI-2, SR-4 | SBOM, dependency lock, change approvals |
| Incident response and recovery | IR-4, CP-9, CP-10 | Response drill, verified restore |
| Cryptographic protection | SC-12, SC-13; CNSA 2.0 as applicable | Crypto inventory, validated module evidence, key lifecycle |
| Assessment | CA-2, CA-7 | Assessment results and remediation plan |

Use standard cryptographic implementations rather than custom algorithms. For an applicable national security system, plan for CNSA 2.0 parameters including ML-KEM-1024 and ML-DSA-87, subject to the applicable profile and transition rules. Algorithm support alone is not FIPS 140 validation or authorization.

## Release gates
1. Document system boundary, data classification, threat model, and control ownership.
2. Verify isolated execution and no physical or production connectivity.
3. Demonstrate least privilege, dependency integrity, logging, and review gates with repeatable tests.
4. Record gaps and remediation in a plan of action and milestones.
5. Before any CUI/NSS use, determine contractual and agency requirements, validate applicable cryptographic modules, complete the required assessment and obtain authorization where required.

The initial design uses local/open-source tooling; hardware, validated products, independent assessments and authorization may entail costs. No paid service is required for this document.

## Official references
- https://www.nsa.gov/Cybersecurity/ZIG/
- https://www.nsa.gov/Resources/CNSA-Suite/
- https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final
- https://csrc.nist.gov/pubs/sp/800/171/r3/final
- https://csrc.nist.gov/projects/cryptographic-module-validation-program

No control is claimed implemented solely by this document. No third-party affiliation is implied.
