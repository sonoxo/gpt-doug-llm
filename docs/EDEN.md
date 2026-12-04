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
