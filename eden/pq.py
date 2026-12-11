"""EDEN-PQ: library-backed hybrid HPKE and mandatory dual signatures."""
from __future__ import annotations

import json

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA65PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey, MLKEM768PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.hpke import (
    AEAD, KDF, KEM, MLKEM768X25519PrivateKey, MLKEM768X25519PublicKey, Suite,
)

from eden import EdenError, MAX_MESSAGE, _canonical, _context, _decode, _encode, _unique

PROFILE = "EDEN-PQ/1"
SUITE = "X-Wing/HPKE-HKDF-SHA256-AES256GCM+MLDSA65+Ed25519"
_FIELDS = {"v", "suite", "ct", "pq_sig", "classical_sig"}
_MAX_WIRE = 2 * MAX_MESSAGE
_SIGN_DOMAIN = b"EDEN-PQ/1/envelope\x00"
_ARTIFACT_DOMAIN = b"EDEN-PQ/1/artifact\x00"


def _suite():
    return Suite(KEM.MLKEM768_X25519, KDF.HKDF_SHA256, AEAD.AES_256_GCM)


def generate_recipient():
    """Return separate ML-KEM and X25519 private keys; retain both securely."""
    return MLKEM768PrivateKey.generate(), X25519PrivateKey.generate()


def generate_signer():
    return MLDSA65PrivateKey.generate(), Ed25519PrivateKey.generate()


def public_pair(private_pair):
    return tuple(key.public_key() for key in private_pair)


def _info(context):
    return b"EDEN-PQ/1/HPKE\x00" + SUITE.encode("ascii") + b"\x00" + _context(context)


def _frame(domain, context, payload):
    ctx = _context(context)
    return domain + len(ctx).to_bytes(4, "big") + ctx + payload


def _sign(keys, payload):
    pq, classical = keys
    if not isinstance(pq, MLDSA65PrivateKey) or not isinstance(classical, Ed25519PrivateKey):
        raise EdenError("both signing private keys required")
    return pq.sign(payload), classical.sign(payload)


def _verify(keys, payload, signatures):
    pq, classical = keys
    if not isinstance(pq, MLDSA65PublicKey) or not isinstance(classical, Ed25519PublicKey):
        raise EdenError("both trusted verification keys required")
    a, b = signatures
    try:
        pq.verify(a, payload)
        classical.verify(b, payload)
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise EdenError("EDEN-PQ signature rejected") from exc


def _bounded(data):
    if not isinstance(data, bytes) or len(data) > MAX_MESSAGE:
        raise EdenError("payload must be bytes, at most 1 MiB")


def sign_artifact(signer, artifact, *, context):
    """Detached dual signatures, distinct from the encrypted-envelope domain."""
    _bounded(artifact)
    return _sign(signer, _frame(_ARTIFACT_DOMAIN, context, artifact))


def verify_artifact(trusted_signer, artifact, signatures, *, context):
    _bounded(artifact)
    _verify(trusted_signer, _frame(_ARTIFACT_DOMAIN, context, artifact), signatures)


def seal(recipient, signer, plaintext, *, context):
    """Recipient and signer are independently authenticated by caller/key custody."""
    _bounded(plaintext)
    pq, classical = recipient
    if not isinstance(pq, MLKEM768PublicKey) or not isinstance(classical, X25519PublicKey):
        raise EdenError("both recipient public keys required")
    ct = _suite().encrypt(plaintext, MLKEM768X25519PublicKey(pq, classical), info=_info(context))
    header = {"v": 1, "suite": SUITE, "ct": _encode(ct)}
    a, b = _sign(signer, _frame(_SIGN_DOMAIN, context, _canonical(header)))
    return _canonical({**header, "pq_sig": _encode(a), "classical_sig": _encode(b)}).decode("ascii")


def unseal(recipient, trusted_signer, envelope, *, context):
    """Verify BOTH signatures before decryption; no classical fallback."""
    pq, classical = recipient
    if not isinstance(pq, MLKEM768PrivateKey) or not isinstance(classical, X25519PrivateKey):
        raise EdenError("both recipient private keys required")
    info = _info(context)
    try:
        if not isinstance(envelope, str) or len(envelope) > _MAX_WIRE:
            raise EdenError("invalid envelope")
        obj = json.loads(envelope, object_pairs_hook=_unique)
        if not isinstance(obj, dict) or set(obj) != _FIELDS:
            raise EdenError("invalid fields")
        if type(obj["v"]) is not int or obj["v"] != 1 or obj["suite"] != SUITE:
            raise EdenError("unsupported suite")
        ct = _decode(obj["ct"])
        overhead = KEM.MLKEM768_X25519.enc_length() + 16
        if not overhead <= len(ct) <= MAX_MESSAGE + overhead:
            raise EdenError("invalid ciphertext length")
        header = {k: obj[k] for k in ("v", "suite", "ct")}
        signatures = (_decode(obj["pq_sig"], 3309), _decode(obj["classical_sig"], 64))
        _verify(trusted_signer, _frame(_SIGN_DOMAIN, context, _canonical(header)), signatures)
        return _suite().decrypt(ct, MLKEM768X25519PrivateKey(pq, classical), info=info)
    except (InvalidTag, InvalidSignature, ValueError, TypeError, RecursionError) as exc:
        raise EdenError("EDEN-PQ envelope rejected") from exc


def selftest():
    recipient, signer = generate_recipient(), generate_signer()
    public, trusted = public_pair(recipient), public_pair(signer)
    data, context = b"EDEN-PQ synthetic health check", "selftest"
    envelope = seal(public, signer, data, context=context)
    if unseal(recipient, trusted, envelope, context=context) != data:
        raise EdenError("round-trip failed")
    for wrong_context in ("other-context",):
        try:
            unseal(recipient, trusted, envelope, context=wrong_context)
        except EdenError:
            pass
        else:
            raise EdenError("context rejection failed")
    sig = sign_artifact(signer, data, context=context)
    verify_artifact(trusted, data, sig, context=context)
    return {"profile": PROFILE, "suite": SUITE, "selftest": "passed", "fallback": False}
