# EDEN / GPT-DOUG-LLM MAX v1

Encrypted Data & Execution Network — local operator-controlled message protection.

Install in your existing local virtual environment: `python -m pip install -e '.[eden]'`.
Run `eden status`, `eden keygen`, `eden seal`, `eden open`, or `eden rotate`.
The MAX shell also supports `/eden status`, `/eden seal`, `/eden open`, and `/eden rotate`.
Use a private terminal: keygen deliberately displays the new random key once; store it in a password manager or OS keychain, never Git, chat, or shell arguments. Encryption and decryption prompt for secrets without echo. Decryption explicitly displays the recovered text as a JSON string. Terminal recording and scrollback can retain displayed material. Python memory is not securely erased.

The Python API takes a random 32-byte key and explicit context. Each message derives a distinct AES-256 key using HKDF-SHA256 with a random 32-byte salt and uses a random 12-byte nonce, with a full GCM tag. Header and caller-supplied context are authenticated. Context is not stored in the envelope; retain it separately. Key fingerprint, salt, nonce and ciphertext length are public metadata. There is no password-derived key mode. Rotation produces a new envelope without changing the original; old copies remain decryptable with the old key. Retain backups of keys and contexts; loss can make recovery impossible.

Scope: explicit single-message encryption (1 MiB maximum), no file crawling or overwriting, no automatic encryption of model memory, no remote key exchange, no replay prevention, no network transport, no forward secrecy, no automated OS keychain provisioning, no post-quantum public-key cryptography, no FIPS certification or independent security audit. Do not expose the API as an unauthenticated remote service. The ontology describes intended relationships, not deployed protection. Production use requires security review and deployment-specific key custody and authorization.

References: NIST SP 800-38D https://csrc.nist.gov/pubs/sp/800/38/d/final ; RFC 5869 https://www.rfc-editor.org/rfc/rfc5869 ; https://cryptography.io/en/stable/hazmat/primitives/aead/

Test: `python -m pytest tests/test_eden.py -q`.

## Generation II: EDEN-PQ (explicit opt-in)

Install `python -m pip install -e '.[eden-pq,test]'`. Run `eden pq-selftest` or `/eden pq-selftest` in MAX. This performs actual encryption, decryption, signing and verification using ephemeral synthetic test keys; no secrets are persisted. The runtime requires a backend supporting X-Wing hybrid HPKE and ML-DSA. Unsupported backends fail closed.

```python
from eden import pq
recipient = pq.generate_recipient()
sender = pq.generate_signer()
# In deployment, authenticate and pin BOTH public key components out of band.
trusted_recipient = pq.public_pair(recipient)
trusted_sender = pq.public_pair(sender)
envelope = pq.seal(trusted_recipient, sender, b'example', context='MAX:example')
assert pq.unseal(recipient, trusted_sender, envelope, context='MAX:example') == b'example'
signatures = pq.sign_artifact(sender, b'build manifest', context='release:v1')
pq.verify_artifact(trusted_sender, b'build manifest', signatures, context='release:v1')
```

Uses library-backed X-Wing (ML-KEM-768/X25519) HPKE with HKDF-SHA256 and AES-256-GCM, plus mandatory ML-DSA-65 and Ed25519 signatures. Version, suite, context and ciphertext are covered by both signatures; both are checked before decryption. Artifact signatures have a separate domain. No algorithm negotiation or downgrade fallback. Original EDEN v1 symmetric API remains separate. This is an application-specific envelope, not a TLS/OpenPGP implementation or FIPS-certified module. Static recipient keys do not provide forward secrecy against later private-key compromise. Replay prevention, persistent key storage, authenticated public key distribution, key revocation, transport, artifact deployment enforcement and automatic infrastructure encryption are not implemented. A production security review is required. Never pass private keys to models or logs. Key pairs returned by the API are in memory; callers must manage secure storage and recovery. Python does not guarantee zeroization.

Standards: https://csrc.nist.gov/pubs/fips/203/final ; https://csrc.nist.gov/pubs/fips/204/final ; library API https://cryptography.io/en/50.0.2/hazmat/primitives/hpke/ .
