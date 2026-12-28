# EDEN AEGIS — independent post-quantum defense prototype

Use Python 3.11/3.12 in a virtual environment: `python -m pip install -r requirements-aegis.txt`, then `python -m eden_aegis.cli selftest`. No paid API or network service needed after installation. Self-test uses synthetic data and temporary keys, not system files.

## Design

* Data: single explicit in-memory message up to 1 MiB using library HPKE ML-KEM-1024/HKDF-SHA512/AES-256-GCM plus ML-DSA-87 sender authentication; identity, release, purpose and ciphertext bound to signature. No fallback, key generation outside seal/open, no automatic filesystem encryption.
* Release integrity: sign or verify a SHA-512 manifest of exact caller-supplied binary stream and artifact identity, with distinct ML-DSA-87 signature context. Works for declared OS images, model weights, RSI checkpoints and SI/quantum research artifacts. Operator pins expected signing key and release; stream from offset zero, and use the same verified immutable bytes. This is not a secure loader or rollback prevention by itself.
* OS protection: use native FileVault on macOS or LUKS2 on Linux, platform secure boot, signed updates and tested offline recovery. Disk encryption is separate from public-key PQ migration; AEGIS never modifies OS disks or boot configuration.
* Key custody: separate offline signing key and recipient decryption key, authenticated public-key distribution, documented rotation/revocation, dual-control release authorization and tested recovery. These are deployment requirements, not implemented storage integrations.
* RSI: no model self-modification, autonomous promotion, authority escalation or secret access. Keep human review and existing emergency stop unchanged.

CNSA-informed algorithm selection, not a CNSA-compliant protocol or NSA/FIPS certification. PQ HPKE suite specifications and interoperability may evolve. Requires security review, validated modules where required, authenticated key custody, replay/rollback protection and OS deployment integration before real use. No forward secrecy for later compromise of static recipient key, no automatic encryption of weights/disks, no remote connectivity. Python memory zeroization is not guaranteed. Do not use for classified data. Independent project, no government affiliation.

References: https://csrc.nist.gov/pubs/fips/203/final ; https://csrc.nist.gov/pubs/fips/204/final ; https://datatracker.ietf.org/doc/html/draft-becker-cnsa2-tls-profile/ ; https://cryptography.io/en/51.0.1/hazmat/primitives/hpke/ .

EDEN PR #558, CL1-NSA #559 and SUPERSEDE #560 are separate unmerged proposals; this prototype imports none of them. Ontology links are conceptual only.
