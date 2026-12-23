"""GPT-MONTEL-MAX: library-backed hybrid HPKE and mandatory dual signatures."""
from __future__ import annotations

import hashlib
import json

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric.ed448 import Ed448PrivateKey, Ed448PublicKey
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA87PrivateKey, MLDSA87PublicKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey, MLKEM1024PublicKey
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.hpke import (
    AEAD, KDF, KEM, MLKEM1024P384PrivateKey, MLKEM1024P384PublicKey, Suite,
)

from eden import EdenError, MAX_MESSAGE, _canonical, _context, _decode, _encode, _unique
from eden import generate_key, seal as classical_seal, unseal as classical_unseal

PROFILE = "GPT-MONTEL-MAX/1"
SUITE = "MLKEM1024-P384/HPKE-HKDF-SHA512-AES256GCM+MLDSA87+Ed448"
_FIELDS = {"v", "suite", "ct", "pq_sig", "classical_sig"}
_MAX_WIRE = 2 * MAX_MESSAGE
_SIGN_DOMAIN = b"GPT-MONTEL-MAX/1/envelope\x00"
_ARTIFACT_DOMAIN = b"GPT-MONTEL-MAX/1/artifact\x00"


def _suite():
    return Suite(KEM.MLKEM1024_P384, KDF.HKDF_SHA512, AEAD.AES_256_GCM)


def generate_recipient():
    """Return separate ML-KEM and P-384 private keys; retain both securely."""
    return MLKEM1024PrivateKey.generate(), ec.generate_private_key(ec.SECP384R1())


def generate_signer():
    return MLDSA87PrivateKey.generate(), Ed448PrivateKey.generate()


def public_pair(private_pair):
    return tuple(key.public_key() for key in private_pair)


def _info(context):
    return b"GPT-MONTEL-MAX/1/HPKE\x00" + SUITE.encode("ascii") + b"\x00" + _context(context)


def _frame(domain, context, payload):
    ctx = _context(context)
    return domain + len(ctx).to_bytes(4, "big") + ctx + payload


def _sign(keys, payload):
    pq, classical = keys
    if not isinstance(pq, MLDSA87PrivateKey) or not isinstance(classical, Ed448PrivateKey):
        raise EdenError("both signing private keys required")
    return pq.sign(payload), classical.sign(payload)


def _verify(keys, payload, signatures):
    pq, classical = keys
    if not isinstance(pq, MLDSA87PublicKey) or not isinstance(classical, Ed448PublicKey):
        raise EdenError("both trusted verification keys required")
    a, b = signatures
    try:
        pq.verify(a, payload)
        classical.verify(b, payload)
    except (InvalidSignature, ValueError, TypeError) as exc:
        raise EdenError("GPT-MONTEL-MAX signature rejected") from exc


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
    if not isinstance(pq, MLKEM1024PublicKey) or not isinstance(classical, ec.EllipticCurvePublicKey) or not isinstance(classical.curve, ec.SECP384R1):
        raise EdenError("both recipient public keys required")
    ct = _suite().encrypt(plaintext, MLKEM1024P384PublicKey(pq, classical), info=_info(context))
    header = {"v": 1, "suite": SUITE, "ct": _encode(ct)}
    a, b = _sign(signer, _frame(_SIGN_DOMAIN, context, _canonical(header)))
    return _canonical({**header, "pq_sig": _encode(a), "classical_sig": _encode(b)}).decode("ascii")


def unseal(recipient, trusted_signer, envelope, *, context):
    """Verify BOTH signatures before decryption; no classical fallback."""
    pq, classical = recipient
    if not isinstance(pq, MLKEM1024PrivateKey) or not isinstance(classical, ec.EllipticCurvePrivateKey) or not isinstance(classical.curve, ec.SECP384R1):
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
        overhead = KEM.MLKEM1024_P384.enc_length() + 16
        if not overhead <= len(ct) <= MAX_MESSAGE + overhead:
            raise EdenError("invalid ciphertext length")
        header = {k: obj[k] for k in ("v", "suite", "ct")}
        signatures = (_decode(obj["pq_sig"], 4627), _decode(obj["classical_sig"], 114))
        _verify(trusted_signer, _frame(_SIGN_DOMAIN, context, _canonical(header)), signatures)
        return _suite().decrypt(ct, MLKEM1024P384PrivateKey(pq, classical), info=info)
    except (InvalidTag, InvalidSignature, ValueError, TypeError, RecursionError) as exc:
        raise EdenError("GPT-MONTEL-MAX envelope rejected") from exc


def selftest():
    recipient, signer = generate_recipient(), generate_signer()
    public, trusted = public_pair(recipient), public_pair(signer)
    data, context = b"GPT-MONTEL-MAX synthetic health check", "selftest"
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

_MODEL_DOMAIN = b"GPT-MONTEL-MAX/1/model-manifest\x00"


def model_manifest(stream, *, release: str, artifact: str) -> bytes:
    """Hash a caller-owned binary stream from its current position in bounded chunks."""
    _context(release)
    _context(artifact)
    digest = hashlib.sha512()
    size = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not isinstance(chunk, bytes):
            raise EdenError("binary stream required")
        if not chunk:
            break
        digest.update(chunk)
        size += len(chunk)
    return _canonical({"model": "gpt-montel", "release": release, "artifact": artifact,
                       "size": size, "sha512": digest.hexdigest()})


def sign_model(signer, stream, *, release: str, artifact: str):
    manifest = model_manifest(stream, release=release, artifact=artifact)
    return _sign(signer, _MODEL_DOMAIN + manifest)


def verify_model(trusted_signer, stream, signatures, *, release: str, artifact: str):
    """Verify the exact supplied bytes and release metadata, not a subsequent file open."""
    manifest = model_manifest(stream, release=release, artifact=artifact)
    _verify(trusted_signer, _MODEL_DOMAIN + manifest, signatures)


def max_selftest():
    """Run both explicit profiles; never silently downgrade to symmetric-only."""
    import io

    result = selftest()
    key = generate_key()
    payload = b"GPT-MONTEL synthetic data"
    wire = classical_seal(key, payload, context="GPT-MONTEL:classical:selftest")
    if classical_unseal(key, wire, context="GPT-MONTEL:classical:selftest") != payload:
        raise EdenError("classical profile failed")
    signer = generate_signer()
    signatures = sign_model(signer, io.BytesIO(payload), release="test", artifact="weights")
    verify_model(public_pair(signer), io.BytesIO(payload), signatures,
                 release="test", artifact="weights")
    return {**result, "classical": "passed", "model_manifest": "passed",
            "automatic_model_encryption": False}
